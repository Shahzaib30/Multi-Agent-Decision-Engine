"""Conditional edge functions — control which node runs next."""

from app.orchestration.graph.state import DecisionState
from app.config import get_settings


def should_escalate_to_human(state: DecisionState) -> str:
    """
    After the consensus node — decide whether human approval is needed.
    Returns: "human_gate" | "store_decision"
    """
    settings = get_settings()
    if state.get("risk_score", 0) >= settings.human_gate_risk_threshold:
        return "human_gate"
    if state.get("confidence_score", 1.0) < settings.human_gate_confidence_floor:
        return "human_gate"
    return "store_decision"


def after_human_gate(state: DecisionState) -> str:
    """
    After human approval — decide next step.
    Returns: "store_decision" | "decompose" (re-run if rejected)
    """
    if state.get("human_approved") is False:
        return "decompose"   # human rejected — re-plan
    return "store_decision"
