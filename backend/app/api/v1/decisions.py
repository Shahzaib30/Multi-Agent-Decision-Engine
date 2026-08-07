"""Decision endpoints — receive problems, return decisions."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import uuid

router = APIRouter()


class DecisionRequest(BaseModel):
    problem: str = Field(..., min_length=10, description="The decision problem to analyse")
    context: dict = Field(default_factory=dict, description="Optional extra context")
    require_human_approval: bool = False


class DecisionResponse(BaseModel):
    trace_id: str
    status: str
    message: str


@router.post("/", response_model=DecisionResponse, status_code=202)
async def create_decision(request: DecisionRequest):
    """
    Submit a decision problem.
    Returns immediately with a trace_id.
    Connect to WS /ws/{trace_id} for real-time agent activity.
    """
    trace_id = str(uuid.uuid4())
    # TODO: hand off to MasterOrchestrator, push to background task queue
    return DecisionResponse(
        trace_id=trace_id,
        status="processing",
        message=f"Decision queued. Stream at /api/v1/ws/{trace_id}",
    )


@router.get("/{trace_id}")
async def get_decision(trace_id: str):
    """Retrieve a completed decision by trace_id."""
    # TODO: query DecisionStore
    raise HTTPException(status_code=404, detail="Decision not found (not yet implemented)")


@router.get("/")
async def list_decisions(limit: int = 20, offset: int = 0):
    """List past decisions from DecisionStore."""
    # TODO: query DecisionStore with pagination
    return {"decisions": [], "total": 0}
