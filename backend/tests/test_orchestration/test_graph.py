"""The LangGraph pipeline, run end to end with a scripted LLM."""

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from tests.fakes import broken, failing_search, fake_search
from tests.scripted import scripted_llm

CONFIG = {"configurable": {"thread_id": "t"}}


def compiled(llm, search=fake_search):
    return build_graph(llm, search).compile(checkpointer=InMemorySaver())


def start(**kwargs):
    return initial_state("t", "Launch now?", **kwargs)


async def test_a_low_risk_confident_decision_runs_to_the_end():
    state = await compiled(scripted_llm()).ainvoke(start(), CONFIG)
    assert state["final_decision"] == "Launch in Q3."
    assert state["vote_tally"]["winner"] == "Launch"
    assert state["risk_score"] == 3.0
    assert [r["task_id"] for r in state["agent_results"]] == ["t1", "t2", "t3"]
    assert state["human_approved"] is None
    # plan + search queries + 3 tasks + 3 arguments + 3 rebuttals + 3 ballots + synthesis, 10 each
    assert state["tokens_used"] == 150


async def test_later_tasks_receive_the_output_of_their_dependencies():
    llm = scripted_llm()
    await compiled(llm).ainvoke(start(), CONFIG)
    assert "Findings from earlier tasks" in llm.prompts("RiskFinding")[0]
    assert "Findings from earlier tasks" not in llm.prompts("ResearchFinding")[0]


@pytest.mark.parametrize(
    ("llm", "kwargs", "reason"),
    [
        (scripted_llm(risk_score=9), {}, "Risk score 9.0"),
        (scripted_llm(confidence=0.1), {}, "Confidence"),
        (scripted_llm(), {"require_human_approval": True}, "requested"),
    ],
)
async def test_the_gate_pauses_the_run_and_says_why(llm, kwargs, reason):
    graph = compiled(llm)
    await graph.ainvoke(start(**kwargs), CONFIG)
    snapshot = await graph.aget_state(CONFIG)
    assert snapshot.next == ("human_gate",)
    assert any(reason in r for r in snapshot.interrupts[0].value["reasons"])


async def test_approval_finishes_the_run():
    graph = compiled(scripted_llm(risk_score=9))
    await graph.ainvoke(start(), CONFIG)
    state = await graph.ainvoke(Command(resume={"approved": True, "notes": ""}), CONFIG)
    assert state["human_approved"] is True
    assert (await graph.aget_state(CONFIG)).next == ()


async def test_rejection_replans_once_with_the_reviewers_notes_then_stops():
    llm = scripted_llm(risk_score=9)
    graph = compiled(llm)
    await graph.ainvoke(start(), CONFIG)

    await graph.ainvoke(Command(resume={"approved": False, "notes": "Too expensive"}), CONFIG)
    assert "Too expensive" in llm.prompts("DecisionPlan")[1]
    assert (await graph.aget_state(CONFIG)).next == ("human_gate",)

    state = await graph.ainvoke(Command(resume={"approved": False, "notes": "Still no"}), CONFIG)
    assert state["human_approved"] is False
    assert len(llm.prompts("DecisionPlan")) == 2
    assert (await graph.aget_state(CONFIG)).next == ()


async def test_search_being_down_does_not_stop_the_decision():
    state = await compiled(scripted_llm(), failing_search).ainvoke(start(), CONFIG)
    assert state["final_decision"] == "Launch in Q3."


async def test_the_run_fails_when_every_agent_fails():
    llm = scripted_llm(Finding=broken, RiskFinding=broken, ResearchFinding=broken)
    with pytest.raises(RuntimeError, match="Every agent failed"):
        await compiled(llm).ainvoke(start(), CONFIG)


async def test_a_missing_risk_score_goes_to_a_human():
    graph = compiled(scripted_llm(RiskFinding=broken))
    await graph.ainvoke(start(), CONFIG)
    reasons = (await graph.aget_state(CONFIG)).interrupts[0].value["reasons"]
    assert any("No risk score" in r for r in reasons)
