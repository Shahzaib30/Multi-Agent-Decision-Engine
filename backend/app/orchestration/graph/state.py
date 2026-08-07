"""LangGraph state definition — the single source of truth flowing through the graph."""

from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages


class DecisionState(TypedDict):
    """
    Immutable snapshot passed between every node in the LangGraph.
    LangGraph merges partial updates — never mutate in place.
    """
    trace_id: str
    problem: str
    context: dict

    # Set by TaskDecomposer
    task_plan: list[dict]       # list of {task_id, type, description, depends_on}

    # Filled in as agents complete their tasks
    agent_results: Annotated[list[dict], add_messages]

    # Set by ConsensusEngine
    debate_transcript: list[dict]
    vote_tally: dict
    final_decision: str
    confidence_score: float
    reasoning_chain: list[str]

    # Set by Platform layer
    risk_score: float
    human_approved: bool | None
    error: str | None
