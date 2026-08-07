"""
Decision Store — PostgreSQL persistence for every completed decision.
Full audit trail: problem → task plan → agent results → debate → vote → final decision.
"""

# TODO: implement using SQLAlchemy async ORM
# Models: Decision, AgentResult, DebateRound, Vote  (see app/db/models.py)
# Key methods:
#   - save(state: DecisionState) -> Decision
#   - get(trace_id: str) -> Decision | None
#   - list(limit, offset) -> list[Decision]
#   - record_outcome(trace_id, outcome) -> None  (closes the feedback loop)
