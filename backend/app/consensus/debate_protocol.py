"""
Debate Protocol — structured multi-round argument between agents.

  Round 1:   each debater takes a position (one of the options) and argues for it
  Round 2+:  each debater must acknowledge the strongest opposing point, then rebut or concede

The acknowledgment is enforced by the reply schema: a rebuttal without one is invalid.
"""

import asyncio
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, Field, create_model

from app.agents.base import AgentResult, format_findings
from app.llm import LLMOutputError, StructuredLLM

Emit = Callable[[str, str | None, dict], None]


def silent(_kind: str, _agent: str | None, _payload: dict) -> None:
    """Default Emit: drop progress events."""


DEBATERS = {
    "reasoning": "You are the reasoning agent. You argue from the merits: evidence, logic and trade-offs.",
    "risk": "You are the risk agent. You argue from what could go wrong and how reversible it is.",
    "critic": "You are the critic agent. You test the popular view and back it only if it survives.",
}
RULES = """You are in a structured debate about a decision. Argue honestly for the option you believe is
best, not the one your role seems to expect. Keep each argument under 120 words."""


class DebateArgument(BaseModel):
    agent_type: str
    round: int
    position: str
    argument: str
    acknowledged_opposing_point: str | None = None


class DebateTranscript(BaseModel):
    rounds: list[list[DebateArgument]] = []
    final_positions: dict[str, str] = {}
    tokens: int = 0

    def as_text(self) -> str:
        return "\n".join(
            f"[round {a.round}] {a.agent_type} for '{a.position}': {a.argument}"
            for r in self.rounds
            for a in r
        )


def argument_schema(options: list[str]) -> type[BaseModel]:
    return create_model("Argument", position=(Literal[tuple(options)], ...), argument=(str, Field(min_length=1)))


def rebuttal_schema(options: list[str]) -> type[BaseModel]:
    return create_model(
        "Rebuttal",
        __base__=argument_schema(options),
        acknowledged_opposing_point=(
            str,
            Field(min_length=1, description="The strongest point made against your position"),
        ),
    )


class DebateProtocol:
    def __init__(self, llm: StructuredLLM, num_rounds: int = 2):
        self._llm = llm
        self.num_rounds = num_rounds

    async def run(
        self, problem: str, options: list[str], evidence: list[AgentResult], emit: Emit = silent
    ) -> DebateTranscript:
        transcript = DebateTranscript()
        for _ in range(self.num_rounds):
            await self.play_round(transcript, problem, options, evidence, emit)
        return transcript

    async def play_round(
        self,
        transcript: DebateTranscript,
        problem: str,
        options: list[str],
        evidence: list[AgentResult],
        emit: Emit = silent,
        instruction: str = "",
    ) -> None:
        """Add one round to the transcript. An agent whose reply fails keeps its last position."""
        number = len(transcript.rounds) + 1
        schema = rebuttal_schema(options) if number > 1 else argument_schema(options)
        prompt = "\n\n".join(
            part
            for part in (
                f"Decision problem: {problem}",
                f"Options: {', '.join(options)}",
                "Findings:\n" + format_findings([r.model_dump() for r in evidence]),
                "Debate so far:\n" + transcript.as_text() if number > 1 else "",
                instruction,
            )
            if part
        )

        async def speak(agent: str) -> DebateArgument | None:
            try:
                reply = await self._llm.structured(schema, f"{DEBATERS[agent]}\n{RULES}", prompt)
            except LLMOutputError:
                return None
            transcript.tokens += reply.tokens
            fields: dict[str, Any] = reply.value.model_dump()
            argument = DebateArgument(agent_type=agent, round=number, **fields)
            emit("debate_round", agent, argument.model_dump())
            return argument

        spoken = [a for a in await asyncio.gather(*map(speak, DEBATERS)) if a]
        transcript.rounds.append(spoken)
        transcript.final_positions.update({a.agent_type: a.position for a in spoken})
