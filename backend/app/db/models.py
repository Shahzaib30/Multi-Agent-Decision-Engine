"""SQLAlchemy ORM models — source of truth for the database schema."""

from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    """Current UTC time without tzinfo, to match the DateTime columns."""
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Decision(Base):
    __tablename__ = "decisions"

    id: Mapped[str] = mapped_column(String, primary_key=True)  # trace_id
    problem: Mapped[str] = mapped_column(String, nullable=False)
    context: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(50), default="processing")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_plan: Mapped[dict] = mapped_column(JSON, default=list)
    debate_transcript: Mapped[list[dict]] = mapped_column(JSON, default=list)
    vote_tally: Mapped[dict] = mapped_column(JSON, default=dict)
    final_decision: Mapped[str | None] = mapped_column(String, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    human_approved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    reasoning_chain: Mapped[dict] = mapped_column(JSON, default=list)
    # from similar past decisions: decision_id, problem, outcome, lesson
    lessons: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    # numbered sources the text cites: number, url, title, reliability, why
    sources: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    total_tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    # per model: {"input_tokens": n, "output_tokens": n}
    token_usage: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    real_world_outcome: Mapped[str | None] = mapped_column(String, nullable=True)  # feedback loop
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    agent_results: Mapped[list["AgentResultRow"]] = relationship(
        back_populates="decision", cascade="all, delete-orphan"
    )
    task_executions: Mapped[list["TaskExecution"]] = relationship(
        back_populates="decision", cascade="all, delete-orphan"
    )
    human_gate_reviews: Mapped[list["HumanGateReview"]] = relationship(
        back_populates="decision", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_decisions_status", "status"),
        Index("ix_decisions_created_at", "created_at"),
        Index("ix_decisions_risk_score", "risk_score"),
        Index("ix_decisions_confidence_score", "confidence_score"),
    )


class AgentResultRow(Base):
    __tablename__ = "agent_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(ForeignKey("decisions.id"))
    agent_type: Mapped[str] = mapped_column(String)
    task_id: Mapped[str] = mapped_column(String)
    output: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    sources: Mapped[dict] = mapped_column(JSON, default=list)
    reasoning_steps: Mapped[dict] = mapped_column(JSON, default=list)
    token_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    tool_calls: Mapped[dict] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    decision: Mapped["Decision"] = relationship(back_populates="agent_results")

    __table_args__ = (
        Index("ix_agent_results_decision_id", "decision_id"),
        Index("ix_agent_results_agent_type", "agent_type"),
    )


class TaskExecution(Base):
    __tablename__ = "task_executions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(ForeignKey("decisions.id"))
    task_id: Mapped[str] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_agent: Mapped[str | None] = mapped_column(String, nullable=True)
    task_type: Mapped[str] = mapped_column(String)
    depends_on: Mapped[dict] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    decision: Mapped["Decision"] = relationship(back_populates="task_executions")

    __table_args__ = (
        Index("ix_task_executions_decision_id", "decision_id"),
        Index("ix_task_executions_status", "status"),
    )


class HumanGateReview(Base):
    __tablename__ = "human_gate_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(ForeignKey("decisions.id"))
    review_id: Mapped[str | None] = mapped_column(String, nullable=True)
    triggered_by: Mapped[str] = mapped_column(String)
    risk_score_at_trigger: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_at_trigger: Mapped[float] = mapped_column(Float, nullable=False)
    decisions_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    outcome: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(String, nullable=True)

    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    triggered_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    timeout_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    decision: Mapped["Decision"] = relationship(back_populates="human_gate_reviews")

    __table_args__ = (
        Index("ix_human_gate_reviews_decision_id", "decision_id"),
        Index("ix_human_gate_reviews_outcome", "outcome"),
    )
