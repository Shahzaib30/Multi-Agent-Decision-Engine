"""Research agent — answers a question from live web search results."""

from collections.abc import Awaitable, Callable
from typing import Any

from app.agents.base import AgentResult, BaseAgent, Finding
from app.llm import StructuredLLM

Search = Callable[[str], Awaitable[dict]]
MAX_QUERY_CHARS = 380  # Tavily rejects queries over 400 characters


class ResearchAgent(BaseAgent):
    agent_type = "research"
    system_prompt = """You are the research agent on a decision team. You report facts, not opinions.
Use the search results you are given. State figures with their dates. When sources disagree, say so.
If the results do not answer the question, say what is missing and lower your confidence."""

    def __init__(self, llm: StructuredLLM, search: Search):
        super().__init__(llm)
        self._search = search

    async def _execute(
        self, task_id: str, task_description: str, context: dict[str, Any]
    ) -> AgentResult:
        query = f"{task_description} {context['problem']}"[:MAX_QUERY_CHARS]
        found = await self._search(query)
        hits = found.get("results", [])
        call = {
            "tool": "web_search",
            "query": query,
            "results": len(hits),
            "error": found.get("error"),
        }

        if hits:
            extra = "Search results:\n" + "\n\n".join(
                f"[{h['title']}]({h['url']})\n{h['content']}" for h in hits
            )
        else:
            extra = "No search results are available. Use general knowledge and say that you did."
        reply = await self._ask(Finding, task_description, context, extra)
        return self._result(task_id, reply, sources=[h["url"] for h in hits], tool_calls=[call])
