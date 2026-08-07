"""LangGraph node functions — each node receives DecisionState and returns a partial update."""

from app.orchestration.graph.state import DecisionState


async def decompose_node(state: DecisionState) -> dict:
    """
    Node: TaskDecomposer
    Input:  problem + context
    Output: task_plan (list of sub-tasks with dependencies)
    """
    # TODO: call TaskDecomposer.decompose(state["problem"], state["context"])
    return {"task_plan": []}


async def route_and_run_agents_node(state: DecisionState) -> dict:
    """
    Node: AgentRouter + parallel agent execution
    Input:  task_plan
    Output: agent_results (one entry per completed task)
    Uses:   asyncio.gather() to run independent tasks concurrently
    """
    # TODO: call AgentRouter.assign(state["task_plan"])
    # TODO: asyncio.gather(*[agent.run(task) for agent, task in assignments])
    return {"agent_results": []}


async def consensus_node(state: DecisionState) -> dict:
    """
    Node: ConsensusEngine
    Input:  agent_results
    Output: debate_transcript, vote_tally, final_decision, confidence_score
    """
    # TODO: call ConsensusEngine.run(state["agent_results"])
    return {"debate_transcript": [], "vote_tally": {}, "final_decision": "", "confidence_score": 0.0}


async def human_gate_node(state: DecisionState) -> dict:
    """
    Node: HumanApprovalGate (conditional — only reached if risk is high)
    Input:  final_decision + confidence_score + risk_score
    Output: human_approved (True/False/None for timeout)
    """
    # TODO: call HumanApprovalGate.request_approval(state)
    return {"human_approved": None}


async def store_decision_node(state: DecisionState) -> dict:
    """
    Node: DecisionStore
    Input:  complete state
    Output: nothing (side effect: writes to PostgreSQL)
    """
    # TODO: call DecisionStore.save(state)
    return {}
