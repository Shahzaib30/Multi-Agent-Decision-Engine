"""Web search tool, backed by Tavily. Returns {"error": ...} on failure, never raises."""

from functools import lru_cache
from typing import Any

from tavily import AsyncTavilyClient

from app.config import get_settings


class WebSearch:
    def __init__(self, client: Any | None, max_results: int = 5):
        self._client = client
        self._max_results = max_results

    async def __call__(self, query: str) -> dict:
        if self._client is None:
            return {"error": "Web search is off: TAVILY_API_KEY is not set"}
        try:
            reply = await self._client.search(query, max_results=self._max_results)
        except Exception as exc:
            return {"error": str(exc)}
        return {
            "results": [
                {"title": r["title"], "url": r["url"], "content": r["content"]}
                for r in reply["results"]
            ]
        }


@lru_cache
def get_web_search() -> WebSearch:
    key = get_settings().tavily_api_key
    return WebSearch(AsyncTavilyClient(api_key=key) if key else None)
