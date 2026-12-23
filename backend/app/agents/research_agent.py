"""Research agent — writes its own search queries, then answers from numbered, rated sources."""

import asyncio
from collections.abc import Awaitable, Callable
from itertools import zip_longest
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.agents.base import AgentResult, BaseAgent, Finding
from app.llm import LLMOutputError, StructuredLLM

Search = Callable[[str], Awaitable[dict]]
MAX_QUERY_CHARS = 380  # Tavily rejects queries over 400 characters
MAX_SOURCES = 9


class SearchQueries(BaseModel):
    queries: list[str] = Field(
        min_length=1, max_length=3, description="Web search queries, each a short phrase"
    )


class SourceNote(BaseModel):
    number: int = Field(description="The number of a search result you used")
    reliability: Literal["high", "medium", "low"]
    why: str = Field(description="A few words: what kind of source it is")


class ResearchFinding(Finding):
    source_notes: list[SourceNote] = Field(
        default=[], description="One entry for each search result you used"
    )


QUERY_PROMPT = """You plan web searches for the research agent on a decision team. Write 2 or 3
search queries that together would answer the task. Make each one short and specific, as a person
would type it into a search engine, and make them cover different angles: for example the current
figures, the experience of others who made the same choice, and the main counter-evidence.
Include the year when recent data matters. Write one query only if the task is very narrow."""


class ResearchAgent(BaseAgent):
    agent_type = "research"
    system_prompt = """You are the research agent on a decision team. You report facts, not opinions.
Use the search results you are given. State figures with their dates. When sources disagree, say so.
If the results do not answer the question, say what is missing and lower your confidence.

Cite the result a fact comes from by its number in square brackets right after the fact, like [2].
Do not cite a number that is not in the list.

Rate each result you use. high: primary data, official statistics, company filings, peer-reviewed
studies. medium: established news outlets and independent analysis. low: vendor marketing, forums,
anonymous or undated pages. Do not rest an important fact on a low source alone; if you must, say
that it is weakly supported."""

    def __init__(self, llm: StructuredLLM, search: Search):
        super().__init__(llm)
        self._search = search

    async def _execute(
        self, task_id: str, task_description: str, context: dict[str, Any]
    ) -> AgentResult:
        queries, query_tokens = await self._queries(task_description, context)
        found = await asyncio.gather(*map(self._search, queries))
        calls = [
            {
                "tool": "web_search",
                "query": query,
                "results": len(reply.get("results", [])),
                "error": reply.get("error"),
            }
            for query, reply in zip(queries, found, strict=True)
        ]
        hits = _merge([reply.get("results", []) for reply in found])

        if hits:
            extra = "Search results:\n" + "\n\n".join(
                f"[{n}] {h['title']} ({h['url']})\n{h['content']}" for n, h in enumerate(hits, 1)
            )
        else:
            extra = "No search results are available. Use general knowledge and say that you did."
        reply = await self._ask(ResearchFinding, task_description, context, extra)

        fields = reply.value.model_dump()
        notes = {n["number"]: n for n in fields.pop("source_notes")}
        details = [
            {
                "number": n,
                "url": h["url"],
                "title": h["title"],
                "reliability": notes[n]["reliability"] if n in notes else None,
                "why": notes[n]["why"] if n in notes else None,
            }
            for n, h in enumerate(hits, 1)
        ]
        return AgentResult(
            agent_type=self.agent_type,
            task_id=task_id,
            tokens_used=reply.tokens + query_tokens,
            reasoning_steps=fields.pop("key_points"),
            sources=[h["url"] for h in hits],
            source_details=details,
            tool_calls=calls,
            **fields,
        )

    async def _queries(
        self, task_description: str, context: dict[str, Any]
    ) -> tuple[list[str], int]:
        user = f"Decision problem: {context['problem']}\n\nResearch task: {task_description}"
        try:
            reply = await self._llm.structured(SearchQueries, QUERY_PROMPT, user)
        except LLMOutputError:
            # One plain query is better than no research
            return [f"{task_description} {context['problem']}"[:MAX_QUERY_CHARS]], 0
        return [q[:MAX_QUERY_CHARS] for q in reply.value.queries], reply.tokens


def _merge(result_lists: list[list[dict]]) -> list[dict]:
    """Take results from each query in turn, so every query is represented, without repeats."""
    merged: dict[str, dict] = {}
    for rank in zip_longest(*result_lists):
        for hit in rank:
            if hit is not None:
                merged.setdefault(hit["url"], hit)
    return list(merged.values())[:MAX_SOURCES]
