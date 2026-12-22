"""A decision can skip the debate, and the debaters are told the background."""

from langgraph.checkpoint.memory import InMemorySaver

from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from tests.fakes import fake_search
from tests.scripted import PLAN, scripted_llm

FIRST = PLAN["options"][0]


def sure(system, user):
    return {"choice": FIRST, "confidence": 0.9}


def unsure(system, user):
    return {"choice": FIRST, "confidence": 0.3}


async def decide(llm, **settings):
    graph = build_graph(llm, fake_search).compile(checkpointer=InMemorySaver())
    state = initial_state("t1", "Should we launch now?", {"background": "Team of six"}, **settings)
    return await graph.ainvoke(state, {"configurable": {"thread_id": "t1"}})


async def test_a_decision_without_debate_is_chosen_by_one_agent():
    llm = scripted_llm(risk_score=2, confidence=0.9, Choice=sure)
    state = await decide(llm, debate=False)
    assert llm.prompts("Argument") == [] and llm.prompts("Ballot") == []
    assert state["debate_transcript"] == []
    assert state["vote_tally"]["winner"] == FIRST
    assert state["vote_tally"]["resolution"] == "no_debate"
    assert state["confidence_score"] == 0.9
    assert state["final_decision"]


async def test_the_agent_choosing_sees_the_findings_and_the_background():
    llm = scripted_llm(risk_score=2, confidence=0.9, Choice=sure)
    await decide(llm, debate=False)
    (prompt,) = llm.prompts("Choice")
    assert "Team of six" in prompt and "Findings:" in prompt


async def test_an_unsure_choice_without_debate_still_waits_for_a_person():
    state = await decide(scripted_llm(risk_score=2, confidence=0.9, Choice=unsure), debate=False)
    assert "__interrupt__" in state


async def test_decisions_are_debated_unless_asked_otherwise():
    llm = scripted_llm(risk_score=2, confidence=0.9, Choice=sure)
    state = await decide(llm)
    assert llm.prompts("Choice") == []
    assert state["vote_tally"]["resolution"] == "decisive"


async def test_debaters_can_be_given_their_own_research():
    llm = scripted_llm(risk_score=2, confidence=0.9)
    graph = build_graph(llm, fake_search, private_research=True).compile(
        checkpointer=InMemorySaver()
    )
    await graph.ainvoke(
        initial_state("t2", "Should we launch now?"), {"configurable": {"thread_id": "t2"}}
    )
    assert all("Evidence only you have found" in prompt for prompt in llm.prompts("Argument"))


async def test_debaters_and_the_synthesizer_are_told_the_background():
    llm = scripted_llm(risk_score=2, confidence=0.9)
    await decide(llm)
    assert all("Team of six" in prompt for prompt in llm.prompts("Argument"))
    assert "Team of six" in llm.prompts("Ballot")[0]
    assert "Team of six" in llm.prompts("Synthesis")[0]
