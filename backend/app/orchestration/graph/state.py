"""LangGraph state definition — the single source of truth flowing through the graph."""

import operator
from typing import Annotated, TypedDict

from app.usage import add_usage


class DecisionState(TypedDict):
    """
    Nodes return partial updates and LangGraph merges them — never mutate in place.
    Everything here is plain JSON data so checkpoints can be stored in Postgres.
    """

    trace_id: str
    problem: str
    context: dict
    require_human_approval: bool
    debate: bool  # False: one agent chooses from the findings, with no debate or vote

    # recall: lessons from similar past decisions with a recorded outcome
    lessons: list[dict]

    # decompose
    options: list[str]
    task_plan: list[dict]

    # run_agents. A re-plan replaces the old results, so there is no append reducer.
    agent_results: list[dict]
    sources: list[dict]  # one numbered list for the decision; text cites it as [3]
    risk_score: float | None  # highest score from any risk task; None if none succeeded

    # consensus
    debate_transcript: list[dict]
    vote_tally: dict  # VoteTally fields plus options, ballots and resolution
    confidence_score: float

    # synthesize
    final_decision: str
    reasoning_chain: list[str]

    # human_gate
    human_approved: bool | None
    reviewer_notes: list[str]  # one per rejection

    tokens_used: Annotated[int, operator.add]
    usage: Annotated[dict, add_usage]  # per model: input and output tokens


def initial_state(
    trace_id: str,
    problem: str,
    context: dict | None = None,
    require_human_approval: bool = False,
    debate: bool = True,
) -> DecisionState:
    return DecisionState(
        trace_id=trace_id,
        problem=problem,
        context=context or {},
        require_human_approval=require_human_approval,
        debate=debate,
        lessons=[],
        options=[],
        task_plan=[],
        agent_results=[],
        sources=[],
        risk_score=None,
        debate_transcript=[],
        vote_tally={},
        confidence_score=0.0,
        final_decision="",
        reasoning_chain=[],
        human_approved=None,
        reviewer_notes=[],
        tokens_used=0,
        usage={},
    )
