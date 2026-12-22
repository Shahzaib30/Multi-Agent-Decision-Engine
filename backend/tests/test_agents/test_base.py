"""Test: AgentResult schema validates correctly."""

from app.agents.base import AgentResult


def test_agent_result_valid():
    r = AgentResult(agent_type="research", task_id="t1", output="test", confidence=0.9)
    assert r.confidence == 0.9
    assert r.error is None
