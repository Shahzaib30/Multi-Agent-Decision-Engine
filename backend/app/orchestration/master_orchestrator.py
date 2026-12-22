"""Master Orchestrator — builds the LangGraph pipeline and drives decisions through it."""

import asyncio
import logging
import time
from collections.abc import Coroutine
from typing import Any

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.agents.research_agent import Search
from app.communication.message_bus import EventBus
from app.communication.schemas import BusEvent, EventType
from app.llm import StructuredLLM
from app.orchestration.graph.edges import after_human_gate, after_synthesis
from app.orchestration.graph.nodes import Nodes
from app.orchestration.graph.state import DecisionState, initial_state
from app.platform.decision_store import DecisionStore
from app.platform.human_gate import notify_reviewers

log = logging.getLogger(__name__)


def build_graph(
    llm: StructuredLLM,
    search: Search,
    voices: dict[str, StructuredLLM] | None = None,
    private_research: bool = False,
) -> StateGraph:
    """decompose → run_agents → consensus → synthesize → (human_gate) → end"""
    nodes = Nodes(llm, search, voices, private_research)
    g = StateGraph(DecisionState)
    g.add_node("decompose", nodes.decompose)
    g.add_node("run_agents", nodes.run_agents)
    g.add_node("consensus", nodes.consensus)
    g.add_node("synthesize", nodes.synthesize)
    g.add_node("human_gate", nodes.human_gate)

    g.add_edge(START, "decompose")
    g.add_edge("decompose", "run_agents")
    g.add_edge("run_agents", "consensus")
    g.add_edge("consensus", "synthesize")
    g.add_conditional_edges("synthesize", after_synthesis, ["human_gate", END])
    g.add_conditional_edges("human_gate", after_human_gate, ["decompose", END])
    return g


class MasterOrchestrator:
    """Runs decisions in the background, saves them, and publishes their progress."""

    def __init__(
        self,
        llm: StructuredLLM,
        search: Search,
        checkpointer: BaseCheckpointSaver,
        store: DecisionStore,
        bus: EventBus,
        voices: dict[str, StructuredLLM] | None = None,
        private_research: bool = False,
    ):
        graph = build_graph(llm, search, voices, private_research)
        self._graph = graph.compile(checkpointer=checkpointer)
        self.store = store
        self.bus = bus
        self._tasks: set[asyncio.Task] = set()

    async def run(
        self,
        trace_id: str,
        problem: str,
        context: dict | None = None,
        require_human_approval: bool = False,
        debate: bool = True,
    ) -> None:
        await self._drive(
            trace_id, initial_state(trace_id, problem, context, require_human_approval, debate)
        )

    async def resume(self, trace_id: str, approved: bool, notes: str) -> None:
        """Continue a paused decision. Claim the review in the store first."""
        await self._drive(trace_id, Command(resume={"approved": approved, "notes": notes}))

    async def recover(self) -> None:
        """Pick up decisions a previous process left unfinished, from their last checkpoint."""
        for trace_id in await self.store.unfinished_ids():
            snapshot = await self._graph.aget_state(_config(trace_id))
            if snapshot.next and not snapshot.interrupts:
                self.spawn(self._drive(trace_id, None))
            else:
                await self.store.fail(
                    trace_id, "The server stopped during this step. Submit it again."
                )

    def spawn(self, work: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(work)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def wait_idle(self) -> None:
        await asyncio.gather(*self._tasks)

    async def shutdown(self) -> None:
        """Stop running work. Unfinished decisions continue on the next start."""
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    async def _drive(self, trace_id: str, graph_input: Any) -> None:
        """Run the graph until it finishes, pauses for a human, or fails."""
        config = _config(trace_id)
        started = time.perf_counter()
        try:
            async for event in self._graph.astream(graph_input, config, stream_mode="custom"):
                await self.bus.publish(BusEvent(trace_id=trace_id, **event))
            snapshot = await self._graph.aget_state(config)
            seconds = time.perf_counter() - started
            if snapshot.interrupts:
                await self._pause(trace_id, snapshot, seconds)
            else:
                rejected = snapshot.values["human_approved"] is False
                status = "rejected" if rejected else "completed"
                await self.store.save(snapshot.values, status, seconds)
                await self._publish(trace_id, EventType.DECISION_STORED, {"status": status})
        except Exception as exc:
            log.exception("Decision %s failed", trace_id)
            try:
                await self.store.fail(trace_id, str(exc))
            finally:
                # Always sent, or a connected client would wait forever
                await self._publish(trace_id, EventType.ERROR, {"message": str(exc)})

    async def _pause(self, trace_id: str, snapshot: Any, seconds: float) -> None:
        reasons = snapshot.interrupts[0].value["reasons"]
        await self.store.save(snapshot.values, "awaiting_human", seconds)
        await self.store.open_review(trace_id, reasons, snapshot.values)
        await self._publish(trace_id, EventType.HUMAN_GATE_FIRED, {"reasons": reasons})
        await notify_reviewers(trace_id, snapshot.values["final_decision"], reasons)

    async def _publish(self, trace_id: str, kind: EventType, payload: dict) -> None:
        await self.bus.publish(BusEvent(trace_id=trace_id, event_type=kind, payload=payload))


def _config(trace_id: str) -> RunnableConfig:
    return {"configurable": {"thread_id": trace_id}}
