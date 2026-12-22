"""
Debate Protocol — structured multi-round argument between agents.

  Round 1:   each debater takes a position (one of the options) and argues for it
  Round 2+:  each debater must acknowledge the strongest opposing point, then rebut or concede

If round 1 is unanimous there is no opposing point to acknowledge. Round 2 then becomes a
challenge round: the critic is assigned to argue the best alternative, and the others must
answer that argument. The critic's own position and vote are not changed by this.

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
CHALLENGER = "critic"
CHALLENGE_RULES = """Every debater chose '{agreed}' in round 1. Agreement that nobody has tested is weak.
For this round only, you are assigned to argue the other side. Pick the alternative with the best
case and make that case as strongly as the findings honestly allow. Do not invent facts.
Keep it under 120 words. This does not change your own view or your later vote."""
ANSWER_THE_CHALLENGE = """The critic was assigned to argue for an alternative, to test the agreement.
Treat that argument as the opposing point: acknowledge its strongest part, then say whether it
changes your position."""


class DebateArgument(BaseModel):
    agent_type: str
    round: int
    position: str
    argument: str
    acknowledged_opposing_point: str | None = None
    stance: Literal["own", "challenge"] = "own"  # challenge: assigned to argue the other side

    def as_line(self) -> str:
        role = ", assigned to argue the other side," if self.stance == "challenge" else ""
        return (
            f"[round {self.round}] {self.agent_type}{role} for '{self.position}': {self.argument}"
        )


class DebateTranscript(BaseModel):
    rounds: list[list[DebateArgument]] = []
    final_positions: dict[str, str] = {}
    tokens: int = 0
    # What each debater found in its own search. The others see it only if it is argued.
    private_evidence: dict[str, str] = {}

    def private_for(self, agent: str | None) -> str:
        found = self.private_evidence.get(agent or "")
        if not found:
            return ""
        return (
            "Evidence only you have found. The others have not seen it, so say what it shows "
            f"if you rely on it:\n{found}"
        )

    def as_text(self) -> str:
        return "\n".join(a.as_line() for r in self.rounds for a in r)

    def agreed_option(self) -> str | None:
        """The option every debater chose in round 1, if they all chose the same one."""
        chosen = {a.position for a in self.rounds[0]} if self.rounds else set()
        return chosen.pop() if len(chosen) == 1 else None


def argument_schema(options: list[str]) -> type[BaseModel]:
    return create_model(
        "Argument", position=(Literal[tuple(options)], ...), argument=(str, Field(min_length=1))
    )


def challenge_schema(options: list[str], agreed: str) -> type[BaseModel]:
    alternatives = tuple(o for o in options if o != agreed)
    return create_model(
        "Challenge", position=(Literal[alternatives], ...), argument=(str, Field(min_length=1))
    )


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
    def __init__(
        self,
        llm: StructuredLLM,
        num_rounds: int = 2,
        voices: dict[str, StructuredLLM] | None = None,
    ):
        """voices: debaters that speak through their own model instead of `llm`."""
        unknown = set(voices or {}) - set(DEBATERS)
        if unknown:
            raise ValueError(f"No such debater: {', '.join(sorted(unknown))}")
        self._llm = llm
        self._voices = voices or {}
        self.num_rounds = num_rounds

    def voice(self, agent: str) -> StructuredLLM:
        return self._voices.get(agent, self._llm)

    async def run(
        self,
        problem: str,
        options: list[str],
        evidence: list[AgentResult],
        emit: Emit = silent,
        private: dict[str, str] | None = None,
    ) -> DebateTranscript:
        transcript = DebateTranscript(private_evidence=private or {})
        await self.play_round(transcript, problem, options, evidence, emit)
        for _ in range(self.num_rounds - 1):
            agreed = transcript.agreed_option() if len(transcript.rounds) == 1 else None
            if not agreed or not await self._challenge_round(
                transcript, problem, options, evidence, emit, agreed
            ):
                await self.play_round(transcript, problem, options, evidence, emit)
        return transcript

    async def _challenge_round(
        self,
        transcript: DebateTranscript,
        problem: str,
        options: list[str],
        evidence: list[AgentResult],
        emit: Emit,
        agreed: str,
    ) -> bool:
        """The critic argues the best alternative, then the others answer. False if it could not."""
        number = len(transcript.rounds) + 1
        try:
            reply = await self.voice(CHALLENGER).structured(
                challenge_schema(options, agreed),
                f"{DEBATERS[CHALLENGER]}\n{CHALLENGE_RULES.format(agreed=agreed)}",
                self._prompt(transcript, problem, options, evidence, agent=CHALLENGER),
            )
        except LLMOutputError:
            return False
        transcript.tokens += reply.tokens
        challenge = DebateArgument(
            agent_type=CHALLENGER, round=number, stance="challenge", **reply.value.model_dump()
        )
        emit("debate_round", CHALLENGER, challenge.model_dump())
        transcript.rounds.append([challenge])  # visible to the debaters who answer it

        others = [agent for agent in DEBATERS if agent != CHALLENGER]
        answers = await self._speeches(
            transcript, number, others, problem, options, evidence, emit, ANSWER_THE_CHALLENGE
        )
        transcript.rounds[-1].extend(answers)
        transcript.final_positions.update({a.agent_type: a.position for a in answers})
        return True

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
        spoken = await self._speeches(
            transcript, number, list(DEBATERS), problem, options, evidence, emit, instruction
        )
        transcript.rounds.append(spoken)
        transcript.final_positions.update({a.agent_type: a.position for a in spoken})

    @staticmethod
    def _prompt(
        transcript: DebateTranscript,
        problem: str,
        options: list[str],
        evidence: list[AgentResult],
        instruction: str = "",
        agent: str | None = None,
    ) -> str:
        parts = (
            f"Decision problem: {problem}",
            f"Options: {', '.join(options)}",
            "Findings:\n" + format_findings([r.model_dump() for r in evidence]),
            transcript.private_for(agent),
            "Debate so far:\n" + transcript.as_text() if transcript.rounds else "",
            instruction,
        )
        return "\n\n".join(part for part in parts if part)

    async def _speeches(
        self,
        transcript: DebateTranscript,
        number: int,
        speakers: list[str],
        problem: str,
        options: list[str],
        evidence: list[AgentResult],
        emit: Emit,
        instruction: str,
    ) -> list[DebateArgument]:
        """One argument from each speaker, in parallel. Speakers whose reply fails are left out."""
        schema = rebuttal_schema(options) if number > 1 else argument_schema(options)

        async def speak(agent: str) -> DebateArgument | None:
            prompt = self._prompt(transcript, problem, options, evidence, instruction, agent)
            try:
                reply = await self.voice(agent).structured(
                    schema, f"{DEBATERS[agent]}\n{RULES}", prompt
                )
            except LLMOutputError:
                return None
            transcript.tokens += reply.tokens
            fields: dict[str, Any] = reply.value.model_dump()
            argument = DebateArgument(agent_type=agent, round=number, **fields)
            emit("debate_round", agent, argument.model_dump())
            return argument

        return [a for a in await asyncio.gather(*map(speak, speakers)) if a]
