"""
Consensus Engine — debate, then vote. If the vote is too close:
  1. one extra debate round on the two leading options, then a second vote
  2. if it is still close, the outcome is marked for a human to settle
"""

import asyncio
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, create_model

from app.agents.base import AgentResult, format_findings
from app.agents.research_agent import MAX_QUERY_CHARS, Search
from app.consensus.debate_protocol import DEBATERS, DebateProtocol, DebateTranscript, Emit, silent
from app.consensus.voting_mechanism import VoteBallot, VoteTally, VotingMechanism
from app.llm import LLMOutputError, StructuredLLM

# What each debater looks for when debaters do their own research
ANGLES = {
    "reasoning": "evidence, data and results",
    "risk": "failures, risks and what went wrong",
    "critic": "criticism and arguments against",
}


class Resolution(StrEnum):
    DECISIVE = "decisive"
    TIEBREAK = "tiebreak_round"
    ESCALATED = "escalated"
    NO_DEBATE = "no_debate"  # one agent chose directly


class ConsensusOutcome(BaseModel):
    transcript: DebateTranscript
    ballots: list[VoteBallot]
    tally: VoteTally
    resolution: Resolution
    tokens: int


class ConsensusEngine:
    def __init__(
        self,
        llm: StructuredLLM,
        voting: VotingMechanism | None = None,
        voices: dict[str, StructuredLLM] | None = None,
        research: Search | None = None,
    ):
        """research: if given, each debater runs one web search of its own before the debate."""
        self._research = research
        self._debate = DebateProtocol(llm, voices=voices)
        self._voting = voting or VotingMechanism()

    async def run(
        self, problem: str, options: list[str], evidence: list[AgentResult], emit: Emit = silent
    ) -> ConsensusOutcome:
        private = await self._private_research(problem, emit) if self._research else {}
        transcript = await self._debate.run(problem, options, evidence, emit, private)
        ballots, vote_tokens = await self._vote(problem, options, evidence, transcript, emit)
        tally = self._voting.tally(ballots)
        resolution = Resolution.DECISIVE

        if not tally.is_decisive:
            leaders = sorted(tally.scores, key=lambda o: tally.scores[o], reverse=True)[:2]
            focus = f"The vote was too close to call. Focus only on '{leaders[0]}' versus '{leaders[1]}'."
            await self._debate.play_round(transcript, problem, options, evidence, emit, focus)
            ballots, more = await self._vote(problem, options, evidence, transcript, emit)
            vote_tokens += more
            tally = self._voting.tally(ballots)
            resolution = Resolution.TIEBREAK if tally.is_decisive else Resolution.ESCALATED

        return ConsensusOutcome(
            transcript=transcript,
            ballots=ballots,
            tally=tally,
            resolution=resolution,
            tokens=transcript.tokens + vote_tokens,
        )

    async def _private_research(self, problem: str, emit: Emit) -> dict[str, str]:
        """One search per debater, each from its own angle. A failed search finds nothing."""
        question = problem.splitlines()[0]  # the background is not a search term

        async def look(agent: str) -> tuple[str, str]:
            query = f"{ANGLES[agent]}: {question}"[:MAX_QUERY_CHARS]
            found = await self._research(query)  # type: ignore[misc]
            hits = found.get("results", [])
            call = {"tool": "web_search", "query": query, "results": len(hits)}
            emit("agent_tool_call", agent, {**call, "error": found.get("error")})
            return agent, "\n\n".join(f"[{h['title']}]({h['url']})\n{h['content']}" for h in hits)

        found = await asyncio.gather(*map(look, DEBATERS))
        return {agent: text for agent, text in found if text}

    async def choose(
        self, problem: str, options: list[str], evidence: list[AgentResult]
    ) -> ConsensusOutcome:
        """No debate and no vote: the reasoning agent picks an option from the findings."""
        schema = create_model(
            "Choice",
            choice=(Literal[tuple(options)], ...),  # type: ignore[misc]
            confidence=(float, Field(ge=0, le=1, description="How sure you are of this choice")),
        )
        prompt = (
            f"Choose the best option.\n\nDecision problem: {problem}\n\n"
            f"Options: {', '.join(options)}\n\n"
            f"Findings:\n{format_findings([r.model_dump() for r in evidence])}"
        )
        reply = await self._debate.voice("reasoning").structured(
            schema, DEBATERS["reasoning"], prompt
        )
        picked = reply.value.model_dump()
        tally = VoteTally(
            winner=picked["choice"],
            scores={},
            strategy_used=self._voting.strategy,
            confidence=picked["confidence"],
            is_decisive=True,
        )
        return ConsensusOutcome(
            transcript=DebateTranscript(),
            ballots=[],
            tally=tally,
            resolution=Resolution.NO_DEBATE,
            tokens=reply.tokens,
        )

    async def _vote(
        self,
        problem: str,
        options: list[str],
        evidence: list[AgentResult],
        transcript: DebateTranscript,
        emit: Emit,
    ) -> tuple[list[VoteBallot], int]:
        schema = create_model(
            "Ballot",
            ranked_options=(
                list[Literal[tuple(options)]],  # type: ignore[misc]
                Field(min_length=1, description="Every option, best first"),
            ),
            confidence=(
                float,
                Field(ge=0, le=1, description="How sure you are of your first choice"),
            ),
        )
        prompt = (
            f"The debate is over. Rank every option from best to worst.\n\nDecision problem: {problem}\n\n"
            f"Options: {', '.join(options)}\n\n"
            f"Findings:\n{format_findings([r.model_dump() for r in evidence])}\n\n"
            f"Debate:\n{transcript.as_text()}"
        )

        async def cast(agent: str) -> tuple[VoteBallot, int] | None:
            try:
                own = transcript.private_for(agent)
                reply = await self._debate.voice(agent).structured(
                    schema, DEBATERS[agent], f"{prompt}\n\n{own}" if own else prompt
                )
            except LLMOutputError:
                return None
            fields = reply.value.model_dump()
            ranking = list(
                dict.fromkeys(fields["ranked_options"] + options)
            )  # dedupe, then fill gaps
            ballot = VoteBallot(
                agent_type=agent, ranked_options=ranking, confidence=fields["confidence"]
            )
            emit("vote_cast", agent, ballot.model_dump())
            return ballot, reply.tokens

        cast_votes = [v for v in await asyncio.gather(*map(cast, DEBATERS)) if v]
        return [ballot for ballot, _ in cast_votes], sum(tokens for _, tokens in cast_votes)
