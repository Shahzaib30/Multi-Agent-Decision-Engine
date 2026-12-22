"""
Working Memory — per-session, ephemeral context stored in Redis.
TTL: configurable (default 2 hours).
Agents read/write their scratchpads here during a single decision run.
"""

import json

import redis.asyncio as redis

from app.config import get_settings


class WorkingMemory:
    def __init__(self):
        self.client = redis.from_url(get_settings().redis_url, decode_responses=True)
        self.ttl = 7200  # 2 hours

    async def set(self, trace_id: str, key: str, value: dict) -> None:
        full_key = f"wm:{trace_id}:{key}"
        await self.client.setex(full_key, self.ttl, json.dumps(value))

    async def get(self, trace_id: str, key: str) -> dict | None:
        full_key = f"wm:{trace_id}:{key}"
        raw = await self.client.get(full_key)
        return json.loads(raw) if raw else None

    async def clear(self, trace_id: str) -> None:
        keys = await self.client.keys(f"wm:{trace_id}:*")
        if keys:
            await self.client.delete(*keys)
