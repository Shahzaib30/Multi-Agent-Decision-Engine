"""SQLAlchemy ORM models — source of truth for the database schema."""

from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Decision(Base):
    __tablename__ = "decisions"

    id:                Mapped[str]      = mapped_column(String, primary_key=True)   # trace_id
    problem:           Mapped[str]      = mapped_column(String, nullable=False)
    context:           Mapped[dict]     = mapped_column(JSON, default={})
    task_plan:         Mapped[dict]     = mapped_column(JSON, default=[])
    final_decision:    Mapped[str]      = mapped_column(String, nullable=True)
    confidence_score:  Mapped[float]    = mapped_column(Float, nullable=True)
    risk_score:        Mapped[float]    = mapped_column(Float, nullable=True)
    human_approved:    Mapped[bool]     = mapped_column(Boolean, nullable=True)
    reasoning_chain:   Mapped[dict]     = mapped_column(JSON, default=[])
    real_world_outcome:Mapped[str]      = mapped_column(String, nullable=True)  # feedback loop
    created_at:        Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at:      Mapped[datetime] = mapped_column(DateTime, nullable=True)

    agent_results:     Mapped[list["AgentResultRow"]] = relationship(back_populates="decision")


class AgentResultRow(Base):
    __tablename__ = "agent_results"

    id:          Mapped[int]  = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[str]  = mapped_column(ForeignKey("decisions.id"))
    agent_type:  Mapped[str]  = mapped_column(String)
    task_id:     Mapped[str]  = mapped_column(String)
    output:      Mapped[str]  = mapped_column(String)
    confidence:  Mapped[float]= mapped_column(Float)
    tool_calls:  Mapped[dict] = mapped_column(JSON, default=[])

    decision: Mapped["Decision"] = relationship(back_populates="agent_results")
