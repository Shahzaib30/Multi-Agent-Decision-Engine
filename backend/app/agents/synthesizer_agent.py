"""Synthesizer — turns the vote result into a decision a person can act on."""

from pydantic import BaseModel, Field

from app.agents.base import AgentResult, format_findings
from app.llm import LLMResult, StructuredLLM


class Synthesis(BaseModel):
    decision: str = Field(min_length=1, description="The recommendation and why, in 1-3 paragraphs")
    reasoning_chain: list[str] = Field(
        min_length=1, description="Key steps from evidence to decision"
    )


class SynthesizerAgent:
    agent_type = "synthesizer"
    system_prompt = """You are the synthesizer agent on a decision team. The team has debated and voted.
Write the final recommendation for the option that won. Do not change the winner.

The reader has not seen the option list, the findings or the debate, so the text must stand on
its own. Describe the recommended course in plain words. Do not refer to option numbers, agents,
the team, the debate or the vote. State each fact directly, with how sure it is, and say what is
not known.

Where a fact comes from a numbered source, keep that number in square brackets right after the
fact, like [3]. Use only numbers from the source list. Never invent a source. Prefer facts from
high and medium reliability sources, and say so when a key fact rests only on a low one.

Cover why this is the best course, the strongest objection to it and how to handle it, and the
first concrete next step. Write plain prose without Markdown."""

    def __init__(self, llm: StructuredLLM):
        self._llm = llm

    async def write(
        self, problem: str, winner: str, results: list[AgentResult], debate: str, sources: str = ""
    ) -> LLMResult[Synthesis]:
        findings = format_findings([r.model_dump() for r in results])
        user = (
            f"Decision problem: {problem}\n\nWinning option: {winner}\n\n"
            f"Findings:\n{findings}\n\nDebate:\n{debate}"
        )
        if sources:
            user += f"\n\nSource list:\n{sources}"
        return await self._llm.structured(Synthesis, self.system_prompt, user)
