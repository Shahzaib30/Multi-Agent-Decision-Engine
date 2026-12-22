"""
Event bus — carries live progress from the orchestrator to connected WebSockets.

In-process on purpose: the API and the orchestrator share one process today. Running several
API workers would need a shared bus (Redis Pub/Sub) behind these same two methods.
"""

import asyncio
from collections import OrderedDict
from collections.abc import AsyncIterator

from app.communication.schemas import BusEvent, EventType

TERMINAL = {EventType.DECISION_STORED, EventType.ERROR}
MAX_TRACES = 200  # how many decisions keep their event history in memory


class EventBus:
    def __init__(self) -> None:
        self._history: OrderedDict[str, list[BusEvent]] = OrderedDict()
        self._changed = asyncio.Condition()

    def has(self, trace_id: str) -> bool:
        return trace_id in self._history

    async def publish(self, event: BusEvent) -> None:
        async with self._changed:
            self._history.setdefault(event.trace_id, []).append(event)
            while len(self._history) > MAX_TRACES:
                self._history.popitem(last=False)
            self._changed.notify_all()

    async def subscribe(self, trace_id: str) -> AsyncIterator[BusEvent]:
        """Every event so far, then live ones. Ends when the decision is finished."""
        sent = 0
        while True:
            async with self._changed:
                await self._changed.wait_for(
                    lambda sent=sent: len(self._history.get(trace_id, [])) > sent
                )
                pending = self._history[trace_id][sent:]
            for event in pending:
                yield event
                sent += 1
                if event.event_type in TERMINAL:
                    return
