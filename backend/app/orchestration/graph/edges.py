"""Conditional edge functions — control which node runs next."""

from langgraph.graph import END

from app.config import get_settings
from app.consensus.engine import Resolution
from app.orchestration.graph.state import DecisionState

MAX_REPLANS = 1


def gate_reasons(state: DecisionState) -> list[str]:
    """Why a person has to look at this decision. Empty means nobody has to."""
    settings = get_settings()
    reasons = []
    if state["require_human_approval"]:
        reasons.append("Approval was requested when the decision was submitted")
    if state["risk_score"] is None:
        reasons.append("No risk score: the risk analysis failed")
    elif state["risk_score"] >= settings.human_gate_risk_threshold:
        reasons.append(
            f"Risk score {state['risk_score']} is at or above {settings.human_gate_risk_threshold}"
        )
    if state["confidence_score"] < settings.human_gate_confidence_floor:
        reasons.append(
            f"Confidence {state['confidence_score']} is below {settings.human_gate_confidence_floor}"
        )
    if "sources" in state and not state["sources"]:  # the key is absent in older checkpoints
        reasons.append(
            "No web sources were found, so the research rests on the model's general knowledge"
        )
    if state["vote_tally"]["resolution"] == Resolution.ESCALATED:
        reasons.append("The vote stayed too close to call after a tiebreak round")
    return reasons


def after_synthesis(state: DecisionState) -> str:
    return "human_gate" if gate_reasons(state) else END


def after_human_gate(state: DecisionState) -> str:
    """A rejected decision is planned again with the reviewer's notes, at most MAX_REPLANS times."""
    rejected = state["human_approved"] is False
    return "decompose" if rejected and len(state["reviewer_notes"]) <= MAX_REPLANS else END
