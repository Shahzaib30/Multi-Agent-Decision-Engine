"""The two baselines the full debate is compared with.

solo:           one agent, one web search, one answer. The cheapest sensible approach.
same_evidence:  one agent that gets the debate's own options and findings, but no debate
                and no vote. This isolates what the debate itself adds.
"""

import time
from typing import Literal

from pydantic import BaseModel, Field, create_model

from app.agents.base import format_findings
from app.agents.research_agent import MAX_QUERY_CHARS, Search
from app.llm import StructuredLLM

# The same brief the synthesizer gets, so answers differ in content and not in format
BRIEF = """Cover why this is the best course, the strongest objection to it and how to handle it,
and the first concrete next step. Write plain prose without Markdown."""
DECISION = Field(min_length=1, description="The recommendation and why, in 1-3 paragraphs")


class SoloAnswer(BaseModel):
    recommendation: str = Field(min_length=1, description="What to do, in one sentence")
    decision: str = DECISION


def pick_schema(options: list[str]) -> type[BaseModel]:
    return create_model("Pick", choice=(Literal[tuple(options)], ...), decision=(str, DECISION))


def _problem(problem: str, background: str) -> str:
    return f"Decision problem: {problem}" + (f"\nBackground: {background}" if background else "")


async def solo(llm: StructuredLLM, search: Search, problem: str, background: str) -> dict:
    started = time.perf_counter()
    found = await search(problem[:MAX_QUERY_CHARS])
    hits = found.get("results", [])
    results = "\n\n".join(f"[{h['title']}]({h['url']})\n{h['content']}" for h in hits)
    reply = await llm.structured(
        SoloAnswer,
        f"You advise on a decision. Recommend one course of action. {BRIEF}",
        f"{_problem(problem, background)}\n\nSearch results:\n{results or 'None available.'}",
    )
    return {
        **reply.value.model_dump(),
        "tokens": reply.tokens,
        "seconds": round(time.perf_counter() - started),
        "sources": len(hits),
    }


async def same_evidence(
    llm: StructuredLLM,
    problem: str,
    background: str,
    options: list[str],
    findings: list[dict],
    brief: str = BRIEF,
) -> dict:
    started = time.perf_counter()
    reply = await llm.structured(
        pick_schema(options),
        f"You advise on a decision. Choose one of the options. {brief}",
        f"{_problem(problem, background)}\n\nOptions: {', '.join(options)}\n\n"
        f"Findings:\n{format_findings(findings)}",
    )
    return {
        **reply.value.model_dump(),
        "tokens": reply.tokens,
        "seconds": round(time.perf_counter() - started),
    }
