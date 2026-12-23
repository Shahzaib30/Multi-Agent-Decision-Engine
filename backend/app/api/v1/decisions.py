"""Decision endpoints — receive problems, return decisions."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from app.api.security import limit_new_decisions
from app.orchestration.master_orchestrator import MasterOrchestrator

router = APIRouter()

# The database stores naive UTC. Say so in the JSON, or browsers read it as local time.
UtcTime = Annotated[datetime, PlainSerializer(lambda t: t.isoformat() + "Z", return_type=str)]


def get_orchestrator(request: Request) -> MasterOrchestrator:
    return request.app.state.orchestrator


Orchestrator = Annotated[MasterOrchestrator, Depends(get_orchestrator)]


class DecisionRequest(BaseModel):
    problem: str = Field(..., min_length=10, description="The decision problem to analyse")
    context: dict = Field(default_factory=dict, description="Optional extra context")
    require_human_approval: bool = False
    debate: bool = Field(
        True, description="False skips the debate and vote: one agent chooses from the findings"
    )


class DecisionAccepted(BaseModel):
    trace_id: str
    status: str
    message: str


class FromRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DecisionSummary(FromRow):
    id: str
    problem: str
    status: str
    confidence_score: float | None
    risk_score: float | None
    cost_usd: float | None  # None when a model's price is not known
    created_at: UtcTime
    completed_at: UtcTime | None


class DecisionList(BaseModel):
    decisions: list[DecisionSummary]
    total: int


class AgentResultOut(FromRow):
    agent_type: str
    task_id: str
    output: str
    confidence: float
    sources: list[str]
    reasoning_steps: list[str]
    token_used: int | None
    duration_seconds: float | None
    error: str | None


class ReviewOut(FromRow):
    triggered_by: str
    outcome: str | None
    reviewer_id: str | None
    review_notes: str | None
    triggered_at: UtcTime
    reviewed_at: UtcTime | None


class DecisionDetail(DecisionSummary):
    context: dict
    error_message: str | None
    task_plan: list[dict]
    agent_results: list[AgentResultOut]
    debate_transcript: list[dict]
    vote_tally: dict
    final_decision: str | None
    reasoning_chain: list[str]
    sources: list[dict] | None  # numbered; the decision text cites them as [3]
    lessons: list[dict] | None  # from similar past decisions; None for decisions made before memory
    human_approved: bool | None
    human_gate_reviews: list[ReviewOut]
    total_tokens_used: int | None
    token_usage: dict | None  # per model: input and output tokens
    total_duration_seconds: float | None
    real_world_outcome: str | None


class ReviewRequest(BaseModel):
    approved: bool
    notes: str = ""
    reviewer: str = "anonymous"


class OutcomeRequest(BaseModel):
    outcome: str = Field(min_length=1)


@router.post(
    "/",
    response_model=DecisionAccepted,
    status_code=202,
    dependencies=[Depends(limit_new_decisions)],
)
async def create_decision(body: DecisionRequest, orchestrator: Orchestrator):
    """
    Submit a decision problem. Returns immediately with a trace_id.
    Connect to WS /api/v1/ws/{trace_id} for live agent activity.
    """
    trace_id = str(uuid.uuid4())
    await orchestrator.store.create(trace_id, body.problem, body.context)
    orchestrator.spawn(
        orchestrator.run(
            trace_id, body.problem, body.context, body.require_human_approval, body.debate
        )
    )
    return DecisionAccepted(
        trace_id=trace_id, status="processing", message=f"Stream at /api/v1/ws/{trace_id}"
    )


@router.get("/", response_model=DecisionList)
async def list_decisions(
    orchestrator: Orchestrator,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    decisions, total = await orchestrator.store.page(limit, offset)
    return {"decisions": decisions, "total": total}


@router.get("/{trace_id}", response_model=DecisionDetail)
async def get_decision(trace_id: str, orchestrator: Orchestrator):
    decision = await orchestrator.store.get(trace_id)
    if decision is None:
        raise HTTPException(404, "Decision not found")
    return decision


@router.post("/{trace_id}/review", status_code=202)
async def review_decision(trace_id: str, body: ReviewRequest, orchestrator: Orchestrator) -> dict:
    """Approve or reject a decision that is waiting for a human. The run then continues."""
    if not await orchestrator.store.claim_review(
        trace_id, body.approved, body.notes, body.reviewer
    ):
        raise HTTPException(409, "This decision is not waiting for a review")
    orchestrator.spawn(orchestrator.resume(trace_id, body.approved, body.notes))
    return {"trace_id": trace_id, "status": "processing"}


@router.post("/{trace_id}/outcome", status_code=204)
async def record_outcome(trace_id: str, body: OutcomeRequest, orchestrator: Orchestrator) -> None:
    """Record what actually happened after the decision was acted on."""
    if not await orchestrator.store.record_outcome(trace_id, body.outcome):
        raise HTTPException(404, "Decision not found")
