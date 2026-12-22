"""Test doubles for the outside world: the LLM and web search."""

from collections.abc import Callable

from pydantic import BaseModel

from app.llm import LLMOutputError, LLMResult

Handler = Callable[[str, str], dict | Exception]


class FakeLLM:
    """Answers by schema name. A handler gets (system, user) and returns the reply as a dict."""

    def __init__(self, **handlers: Handler):
        self.handlers = handlers
        self.calls: list[tuple[str, str, str]] = []

    async def structured(self, schema: type[BaseModel], system: str, user: str) -> LLMResult:
        self.calls.append((schema.__name__, system, user))
        reply = self.handlers[schema.__name__](system, user)
        if isinstance(reply, Exception):
            raise reply
        return LLMResult(value=schema.model_validate(reply), tokens=10)

    def prompts(self, schema_name: str) -> list[str]:
        return [user for name, _, user in self.calls if name == schema_name]


def broken(_system: str, _user: str) -> Exception:
    return LLMOutputError("model returned nonsense")


async def fake_search(query: str) -> dict:
    return {
        "results": [
            {"title": "Report", "url": "https://example.com/r", "content": "Demand is up 12%."}
        ]
    }


async def failing_search(query: str) -> dict:
    return {"error": "Tavily is down"}


def speaker(system: str) -> str:
    """Which agent a system prompt belongs to."""
    return next(
        a for a in ("research", "reasoning", "risk", "critic") if f"the {a} agent" in system
    )
