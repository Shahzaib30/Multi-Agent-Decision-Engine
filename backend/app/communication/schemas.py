"""Typed message schemas for the Comms Bus."""

from enum import StrEnum

from pydantic import BaseModel


class EventType(StrEnum):
    LESSONS_RECALLED = "lessons_recalled"
    PLAN_READY = "plan_ready"
    AGENT_STARTED = "agent_started"
    AGENT_TOOL_CALL = "agent_tool_call"
    AGENT_COMPLETED = "agent_completed"
    DEBATE_ROUND = "debate_round"
    VOTE_CAST = "vote_cast"
    CONSENSUS_REACHED = "consensus_reached"
    HUMAN_GATE_FIRED = "human_gate_fired"
    DECISION_STORED = "decision_stored"
    ERROR = "error"


class BusEvent(BaseModel):
    trace_id: str
    event_type: EventType
    agent_type: str | None = None
    payload: dict = {}
