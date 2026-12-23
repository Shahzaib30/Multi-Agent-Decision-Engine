"""
Decision Store — PostgreSQL persistence for every decision.
Full audit trail: problem → task plan → agent results → debate → vote → final decision → outcome.
"""

from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from app.db.models import AgentResultRow, Decision, HumanGateReview, TaskExecution, utcnow
from app.orchestration.graph.state import DecisionState
from app.usage import cost_usd

FINISHED = {"completed", "rejected", "expired"}


class DecisionStore:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]):
        self._sessions = sessions

    async def create(self, trace_id: str, problem: str, context: dict) -> None:
        async with self._sessions.begin() as db:
            db.add(Decision(id=trace_id, problem=problem, context=context, status="processing"))

    async def get(self, trace_id: str) -> Decision | None:
        async with self._sessions() as db:
            return await _load(db, trace_id)

    async def page(self, limit: int, offset: int) -> tuple[list[Decision], int]:
        async with self._sessions() as db:
            rows = await db.scalars(
                select(Decision).order_by(Decision.created_at.desc()).limit(limit).offset(offset)
            )
            total = await db.scalar(select(func.count()).select_from(Decision))
            return list(rows), total or 0

    async def totals(self) -> dict:
        """Counts by status, and the tokens, cost and time of every decision."""
        async with self._sessions() as db:
            rows = await db.execute(
                select(
                    Decision.status,
                    func.count(),
                    func.coalesce(func.sum(Decision.total_tokens_used), 0),
                    func.coalesce(func.sum(Decision.cost_usd), 0.0),
                    func.coalesce(func.sum(Decision.total_duration_seconds), 0.0),
                ).group_by(Decision.status)
            )
            found = rows.all()
        return {
            "by_status": {status: count for status, count, *_ in found},
            "tokens": sum(r[2] for r in found),
            "cost_usd": round(sum(r[3] for r in found), 4),
            "seconds": round(sum(r[4] for r in found), 2),
        }

    async def with_outcomes(self, limit: int = 300) -> list[dict]:
        """Finished decisions whose real outcome was recorded, newest first. Memory reads these."""
        async with self._sessions() as db:
            rows = await db.execute(
                select(
                    Decision.id,
                    Decision.problem,
                    Decision.final_decision,
                    Decision.real_world_outcome,
                )
                .where(
                    Decision.status == "completed",
                    Decision.real_world_outcome.is_not(None),
                    Decision.final_decision.is_not(None),
                )
                .order_by(Decision.created_at.desc())
                .limit(limit)
            )
            return [
                {"id": i, "problem": p, "decision": d, "outcome": o} for i, p, d, o in rows.all()
            ]

    async def unfinished_ids(self) -> list[str]:
        async with self._sessions() as db:
            return list(
                await db.scalars(select(Decision.id).where(Decision.status == "processing"))
            )

    async def save(self, state: DecisionState, status: str, seconds: float) -> None:
        """Write the graph state. After a re-plan this replaces the earlier attempt's rows."""
        async with self._sessions.begin() as db:
            d = await _load(db, state["trace_id"])
            if d is None:
                raise LookupError(f"Decision {state['trace_id']} does not exist")
            d.status = status
            d.task_plan = state["task_plan"]
            d.debate_transcript = state["debate_transcript"]
            d.vote_tally = state["vote_tally"]
            d.final_decision = state["final_decision"]
            d.reasoning_chain = state["reasoning_chain"]
            d.lessons = state.get("lessons") or []
            d.sources = state.get("sources") or []
            d.confidence_score = state["confidence_score"]
            d.risk_score = state["risk_score"]
            d.human_approved = state["human_approved"]
            d.total_tokens_used = state["tokens_used"]
            d.token_usage = (
                state.get("usage") or {}
            )  # absent in runs checkpointed before it existed
            d.cost_usd = cost_usd(d.token_usage)
            d.total_duration_seconds = round((d.total_duration_seconds or 0) + seconds, 2)
            d.completed_at = utcnow() if status in FINISHED else None

            results = {r["task_id"]: r for r in state["agent_results"]}
            d.agent_results = [_result_row(r) for r in results.values()]
            d.task_executions = [
                TaskExecution(
                    task_id=t["task_id"],
                    description=t["description"],
                    assigned_agent=t["type"],
                    task_type=t["type"],
                    depends_on=t["depends_on"],
                    status="failed" if results[t["task_id"]]["error"] else "completed",
                )
                for t in state["task_plan"]
            ]

    async def fail(self, trace_id: str, message: str) -> None:
        async with self._sessions.begin() as db:
            await db.execute(
                update(Decision)
                .where(Decision.id == trace_id)
                .values(status="failed", error_message=message, completed_at=utcnow())
            )

    async def open_review(
        self, trace_id: str, reasons: list[str], state: DecisionState, timeout_seconds: int
    ) -> None:
        async with self._sessions.begin() as db:
            db.add(
                HumanGateReview(
                    decision_id=trace_id,
                    timeout_at=utcnow() + timedelta(seconds=timeout_seconds),
                    triggered_by="; ".join(reasons),
                    # The column is NOT NULL; a missing score counts as maximum risk
                    risk_score_at_trigger=10.0
                    if state["risk_score"] is None
                    else state["risk_score"],
                    confidence_at_trigger=state["confidence_score"],
                    decisions_summary={"decision": state["final_decision"]},
                )
            )

    async def claim_review(self, trace_id: str, approved: bool, notes: str, reviewer: str) -> bool:
        """Record the answer. False if the decision is not waiting, so two answers cannot both win."""
        async with self._sessions.begin() as db:
            claimed = await db.execute(
                update(Decision)
                .where(Decision.id == trace_id, Decision.status == "awaiting_human")
                .values(status="processing")
            )
            if claimed.rowcount != 1:
                return False
            await db.execute(
                update(HumanGateReview)
                .where(HumanGateReview.decision_id == trace_id, HumanGateReview.outcome.is_(None))
                .values(
                    outcome="approved" if approved else "rejected",
                    reviewer_id=reviewer,
                    review_notes=notes,
                    reviewed_at=utcnow(),
                )
            )
            return True

    async def expire_overdue(self, now: datetime) -> list[str]:
        """Mark decisions whose review is past its time limit as expired. Returns their ids."""
        async with self._sessions.begin() as db:
            overdue = list(
                await db.scalars(
                    select(HumanGateReview.decision_id)
                    .join(Decision, Decision.id == HumanGateReview.decision_id)
                    .where(
                        Decision.status == "awaiting_human",
                        HumanGateReview.outcome.is_(None),
                        HumanGateReview.timeout_at <= now,
                    )
                )
            )
            if overdue:
                await db.execute(
                    update(Decision)
                    .where(Decision.id.in_(overdue), Decision.status == "awaiting_human")
                    .values(status="expired", completed_at=now)
                )
                await db.execute(
                    update(HumanGateReview)
                    .where(
                        HumanGateReview.decision_id.in_(overdue),
                        HumanGateReview.outcome.is_(None),
                    )
                    .values(outcome="expired", reviewed_at=now)
                )
            return overdue

    async def record_outcome(self, trace_id: str, outcome: str) -> bool:
        async with self._sessions.begin() as db:
            result = await db.execute(
                update(Decision).where(Decision.id == trace_id).values(real_world_outcome=outcome)
            )
            return result.rowcount == 1


async def _load(db: AsyncSession, trace_id: str) -> Decision | None:
    return await db.scalar(
        select(Decision)
        .where(Decision.id == trace_id)
        .options(
            selectinload(Decision.agent_results),
            selectinload(Decision.task_executions),
            selectinload(Decision.human_gate_reviews),
        )
    )


def _result_row(r: dict) -> AgentResultRow:
    return AgentResultRow(
        agent_type=r["agent_type"],
        task_id=r["task_id"],
        output=r["output"],
        confidence=r["confidence"],
        sources=r["sources"],
        reasoning_steps=r["reasoning_steps"],
        tool_calls=r["tool_calls"],
        token_used=r["tokens_used"],
        duration_seconds=r["duration_seconds"],
        error=r["error"],
    )
