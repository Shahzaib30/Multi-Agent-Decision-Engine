"""
Comms Bus — Redis Pub/Sub for agent-to-agent messaging and event streaming.

Two purposes:
  1. Agent-to-agent: agents publish findings, peers subscribe and respond
  2. Event streaming: orchestrator publishes state changes → WebSocket picks them up
"""

import json
import redis.asyncio as redis
from app.config import get_settings


class MessageBus:
    def __init__(self):
        self.client = redis.from_url(get_settings().redis_url)

    async def publish(self, channel: str, message: dict) -> None:
        await self.client.publish(channel, json.dumps(message))

    async def subscribe(self, channel: str):
        pubsub = self.client.pubsub()
        await pubsub.subscribe(channel)
        return pubsub

    def decision_channel(self, trace_id: str) -> str:
        return f"decision:{trace_id}"

    def agent_channel(self, agent_type: str) -> str:
        return f"agent:{agent_type}"
