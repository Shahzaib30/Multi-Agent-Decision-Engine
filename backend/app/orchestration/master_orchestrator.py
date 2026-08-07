"""Master Orchestrator — builds and runs the LangGraph decision pipeline."""

from langgraph.graph import StateGraph, END

from app.orchestration.graph.state import DecisionState
from app.orchestration.graph.nodes import (
    decompose_node, route_and_run_agents_node,
    consensus_node, human_gate_node, store_decision_node,
)
from app.orchestration.graph.edges import should_escalate_to_human, after_human_gate


def build_graph() -> StateGraph:
    """Construct the LangGraph state machine."""
    g = StateGraph(DecisionState)

    g.add_node("decompose",       decompose_node)
    g.add_node("run_agents",      route_and_run_agents_node)
    g.add_node("consensus",       consensus_node)
    g.add_node("human_gate",      human_gate_node)
    g.add_node("store_decision",  store_decision_node)

    g.set_entry_point("decompose")
    g.add_edge("decompose",      "run_agents")
    g.add_edge("run_agents",     "consensus")
    g.add_conditional_edges("consensus", should_escalate_to_human)
    g.add_conditional_edges("human_gate", after_human_gate)
    g.add_edge("store_decision", END)

    return g


class MasterOrchestrator:
    def __init__(self):
        self.graph = build_graph().compile()

    async def run(self, trace_id: str, problem: str, context: dict = {}) -> DecisionState:
        """Run the full decision pipeline and return final state."""
        initial_state: DecisionState = {
            "trace_id": trace_id,
            "problem": problem,
            "context": context,
            "task_plan": [],
            "agent_results": [],
            "debate_transcript": [],
            "vote_tally": {},
            "final_decision": "",
            "confidence_score": 0.0,
            "reasoning_chain": [],
            "risk_score": 0.0,
            "human_approved": None,
            "error": None,
        }
        return await self.graph.ainvoke(initial_state)
