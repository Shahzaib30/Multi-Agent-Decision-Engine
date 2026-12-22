"""Keep the number of model requests in flight under the account's limit."""

import asyncio

from pydantic import BaseModel

from app.llm import LLMResult, StructuredLLM


class Throttled:
    """Wraps an LLM. Every wrapper that shares a gate counts against the same limit."""

    def __init__(self, llm: StructuredLLM, gate: asyncio.Semaphore, wait: float = 5.0):
        self._llm, self._gate, self._wait = llm, gate, wait

    async def structured[T: BaseModel](
        self, schema: type[T], system: str, user: str
    ) -> LLMResult[T]:
        for attempt in range(1, 6):
            async with self._gate:
                try:
                    return await self._llm.structured(schema, system, user)
                except Exception as exc:
                    if "RateLimit" not in type(exc).__name__ or attempt == 5:
                        raise
            await asyncio.sleep(self._wait * attempt)
        raise AssertionError("unreachable")
