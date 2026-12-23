"""LangGraph node functions — each node receives DecisionState and returns a partial update."""

import asyncio

from langgraph.config import get_stream_writer
from langgraph.types import interrupt

from app.agents.base import AgentResult, BaseAgent
from app.agents.critic_agent import CriticAgent
from app.agents.reasoning_agent import ReasoningAgent
from app.agents.research_agent import ResearchAgent, Search
from app.agents.risk_agent import RiskAgent
from app.agents.synthesizer_agent import SynthesizerAgent
from app.communication.schemas import EventType
from app.consensus.debate_protocol import DebateArgument, Emit
from app.consensus.engine import ConsensusEngine
from app.llm import StructuredLLM
from app.orchestration.citations import SourceList, clean_citations, format_sources
from app.orchestration.graph.edges import gate_reasons
from app.orchestration.graph.state import DecisionState
from app.orchestration.task_decomposer import SubTask, TaskDecomposer, execution_waves
from app.platform.memory import LoadPast, Memory, format_lessons


def _emitter() -> Emit:
    """Progress events go out on LangGraph's custom stream, tagged by type and agent."""
    write = get_stream_writer()

    def emit(kind: str, agent: str | None, payload: dict) -> None:
        write({"event_type": kind, "agent_type": agent, "payload": payload})

    return emit


class Nodes:
    def __init__(
        self,
        llm: StructuredLLM,
        search: Search,
        voices: dict[str, StructuredLLM] | None = None,
        private_research: bool = False,
        past: LoadPast | None = None,
    ):
        self._memory = Memory(llm, past) if past else None
        self._decomposer = TaskDecomposer(llm)
        self._consensus = ConsensusEngine(
            llm, voices=voices, research=search if private_research else None
        )
        self._synthesizer = SynthesizerAgent(llm)
        self._agents: dict[str, BaseAgent] = {
            "research": ResearchAgent(llm, search),
            "reasoning": ReasoningAgent(llm),
            "risk": RiskAgent(llm),
            "critic": CriticAgent(llm),
        }

    async def recall(self, state: DecisionState) -> dict:
        """problem → lessons from similar past decisions whose outcome is known"""
        if self._memory is None:
            return {"lessons": []}
        lessons, tokens = await self._memory.recall(state["problem"])
        if lessons:
            _emitter()(EventType.LESSONS_RECALLED, None, {"lessons": lessons})
        return {"lessons": lessons, "tokens_used": tokens}

    async def decompose(self, state: DecisionState) -> dict:
        """problem + context → options and task_plan"""
        context = dict(state["context"])
        if _lessons(state):
            context["lessons_from_similar_past_decisions"] = [
                f"{x['outcome']} Lesson: {x['lesson']}" for x in _lessons(state)
            ]
        if state["reviewer_notes"]:
            context["reviewer_rejected_last_decision_because"] = state["reviewer_notes"][-1]
        result = await self._decomposer.decompose(state["problem"], context)
        plan = result.value.model_dump()
        _emitter()(EventType.PLAN_READY, None, plan)
        return {
            "options": plan["options"],
            "task_plan": plan["tasks"],
            "tokens_used": result.tokens,
        }

    async def run_agents(self, state: DecisionState) -> dict:
        """task_plan → agent_results. Tasks that do not depend on each other run concurrently."""
        emit = _emitter()
        done: dict[str, AgentResult] = {}
        sources = SourceList()

        async def run_task(task: SubTask) -> None:
            emit(
                EventType.AGENT_STARTED,
                task.type,
                {"task_id": task.task_id, "task": task.description},
            )
            context = {
                "problem": state["problem"],
                "options": state["options"],
                "background": state["context"],
                "lessons": format_lessons(_lessons(state)),
                "findings": [done[dep].model_dump() for dep in task.depends_on],
            }
            result = await self._agents[task.type].run(task.task_id, task.description, context)
            result = sources.add(result)  # one numbering for the whole decision
            emit(EventType.AGENT_COMPLETED, task.type, result.model_dump())
            wave_results[task.task_id] = result

        tasks = [SubTask(**t) for t in state["task_plan"]]
        for wave in execution_waves(tasks):
            wave_results: dict[str, AgentResult] = {}
            await asyncio.gather(*map(run_task, wave))
            done.update(wave_results)

        results = [done[t.task_id] for t in tasks]
        if all(r.error for r in results):
            raise RuntimeError(f"Every agent failed. First error: {results[0].error}")
        risk_scores = [r.risk_score for r in results if r.risk_score is not None]
        return {
            "agent_results": [r.model_dump() for r in results],
            "sources": sources.items,
            "risk_score": max(risk_scores, default=None),
            "tokens_used": sum(r.tokens_used for r in results),
        }

    async def consensus(self, state: DecisionState) -> dict:
        """agent_results → debate_transcript, vote_tally, confidence_score"""
        emit = _emitter()
        # Decisions checkpointed before this setting existed have no "debate" key
        if state.get("debate", True):
            outcome = await self._consensus.run(
                _brief(state), state["options"], _successful(state), emit
            )
        else:
            outcome = await self._consensus.choose(
                _brief(state), state["options"], _successful(state)
            )
        tally = {
            **outcome.tally.model_dump(mode="json"),
            "options": state["options"],
            "ballots": [b.model_dump() for b in outcome.ballots],
            "resolution": outcome.resolution.value,
        }
        emit(EventType.CONSENSUS_REACHED, None, tally)
        return {
            "debate_transcript": [
                a.model_dump() for round_ in outcome.transcript.rounds for a in round_
            ],
            "vote_tally": tally,
            "confidence_score": outcome.tally.confidence,
            "tokens_used": outcome.tokens,
        }

    async def synthesize(self, state: DecisionState) -> dict:
        """winning option + evidence → the written decision"""
        debate = "\n".join(DebateArgument(**a).as_line() for a in state["debate_transcript"])
        listed = state.get("sources") or []  # absent in runs checkpointed before sources existed
        result = await self._synthesizer.write(
            _brief(state),
            state["vote_tally"]["winner"],
            _successful(state),
            debate,
            format_sources(listed),
        )
        valid = {s["number"] for s in listed}
        return {
            "final_decision": clean_citations(result.value.decision, valid),
            "reasoning_chain": [
                clean_citations(step, valid) for step in result.value.reasoning_chain
            ],
            "tokens_used": result.tokens,
        }

    async def human_gate(self, state: DecisionState) -> dict:
        """Pause until a reviewer answers. Resumes with {"approved": bool, "notes": str}."""
        answer = interrupt({"reasons": gate_reasons(state)})
        if answer["approved"]:
            return {"human_approved": True}
        return {
            "human_approved": False,
            "reviewer_notes": [*state["reviewer_notes"], answer.get("notes") or "No reason given"],
        }


def _brief(state: DecisionState) -> str:
    """The problem with the background the person gave, for prompts after the research stage."""
    background = "; ".join(str(v) for v in state["context"].values() if v)
    brief = state["problem"] + (f"\nBackground: {background}" if background else "")
    if _lessons(state):
        brief += "\nLessons from similar past decisions:\n" + format_lessons(_lessons(state))
    return brief


def _lessons(state: DecisionState) -> list[dict]:
    # Decisions checkpointed before memory existed have no "lessons" key
    return state.get("lessons") or []


def _successful(state: DecisionState) -> list[AgentResult]:
    return [AgentResult(**r) for r in state["agent_results"] if not r["error"]]
