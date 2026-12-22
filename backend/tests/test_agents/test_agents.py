"""Specialist agents: what each one adds to the shared AgentResult."""

import pytest

from app.agents.critic_agent import CriticAgent
from app.agents.reasoning_agent import ReasoningAgent
from app.agents.research_agent import ResearchAgent
from app.agents.risk_agent import RiskAgent
from app.agents.synthesizer_agent import SynthesizerAgent
from tests.fakes import FakeLLM, broken, failing_search, fake_search

FINDING = {"output": "Demand is growing.", "confidence": 0.8, "key_points": ["read report"]}


def test_the_reply_format_does_not_ask_the_model_for_its_reasoning():
    # Asking for "reasoning steps" trips a safety filter on current Claude models
    import json

    from app.agents.base import Finding
    from app.agents.risk_agent import RiskFinding

    for schema in (Finding, RiskFinding):
        assert "reasoning" not in json.dumps(schema.model_json_schema()).lower()


async def test_an_agents_key_points_are_kept_with_its_result():
    llm = FakeLLM(Finding=lambda s, u: FINDING)
    result = await ReasoningAgent(llm).run("t2", "Weigh the options", CONTEXT)
    assert result.reasoning_steps == ["read report"]


CONTEXT = {"problem": "Launch now?", "options": ["Launch", "Wait"], "findings": []}


async def test_research_grounds_its_answer_in_search_results_and_cites_them():
    llm = FakeLLM(Finding=lambda s, u: FINDING)
    result = await ResearchAgent(llm, fake_search).run("t1", "Market demand", CONTEXT)
    assert "Demand is up 12%." in llm.prompts("Finding")[0]
    assert result.sources == ["https://example.com/r"]
    assert result.tool_calls[0]["tool"] == "web_search"


async def test_research_still_answers_when_search_fails():
    llm = FakeLLM(Finding=lambda s, u: FINDING)
    result = await ResearchAgent(llm, failing_search).run("t1", "Market demand", CONTEXT)
    assert result.error is None
    assert result.sources == []
    assert "No search results" in llm.prompts("Finding")[0]


@pytest.mark.parametrize("agent_class", [ReasoningAgent, CriticAgent])
async def test_analysts_see_findings_from_earlier_tasks(agent_class):
    llm = FakeLLM(Finding=lambda s, u: FINDING)
    context = {
        **CONTEXT,
        "findings": [{"agent_type": "research", "output": "Rivals launch in May."}],
    }
    result = await agent_class(llm).run("t2", "Weigh the options", context)
    assert "Rivals launch in May." in llm.prompts("Finding")[0]
    assert (result.output, result.confidence, result.tokens_used) == ("Demand is growing.", 0.8, 10)


async def test_risk_agent_returns_a_risk_score():
    llm = FakeLLM(RiskFinding=lambda s, u: {**FINDING, "risk_score": 8.5})
    result = await RiskAgent(llm).run("t3", "Assess risk", CONTEXT)
    assert result.risk_score == 8.5


async def test_a_failing_agent_reports_the_error_instead_of_raising():
    result = await ReasoningAgent(FakeLLM(Finding=broken)).run("t2", "Weigh", CONTEXT)
    assert "nonsense" in result.error
    assert result.confidence == 0.0


async def test_synthesizer_writes_the_decision_for_the_winning_option():
    reply = {"decision": "Launch in Q3.", "reasoning_chain": ["Demand is up", "Risk is low"]}
    llm = FakeLLM(Synthesis=lambda s, u: reply)
    synthesis = await SynthesizerAgent(llm).write("Launch now?", "Launch", [], "risk: agreed")
    assert synthesis.value.decision == "Launch in Q3."
    assert "Launch" in llm.prompts("Synthesis")[0]
