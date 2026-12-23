"""Numbered sources: one list per decision, and citations that point into it."""

from langgraph.checkpoint.memory import InMemorySaver

from app.agents.base import AgentResult
from app.orchestration.citations import SourceList, clean_citations
from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from tests.fakes import failing_search, fake_search
from tests.scripted import scripted_llm

CONFIG = {"configurable": {"thread_id": "t"}}


def research(output: str, *urls: str) -> AgentResult:
    details = [
        {"number": n, "url": u, "title": u, "reliability": "high", "why": "x"}
        for n, u in enumerate(urls, 1)
    ]
    return AgentResult(
        agent_type="research",
        task_id="t",
        output=output,
        confidence=0.8,
        reasoning_steps=["see [1]"],
        sources=list(urls),
        source_details=details,
    )


def test_two_research_tasks_share_one_numbered_list():
    sources = SourceList()
    first = sources.add(research("Up 12% [1]. Flat [2].", "https://a", "https://b"))
    second = sources.add(research("May [1]; also [2].", "https://c", "https://a"))
    assert [(s["number"], s["url"]) for s in sources.items] == [
        (1, "https://a"),
        (2, "https://b"),
        (3, "https://c"),
    ]
    assert first.output == "Up 12% [1]. Flat [2]."
    assert second.output == "May [3]; also [1]."
    assert second.reasoning_steps == ["see [3]"]
    assert [d["number"] for d in second.source_details] == [3, 1]


def test_grouped_citations_are_renumbered_and_unknown_ones_removed():
    sources = SourceList()
    sources.add(research("x", "https://a"))
    result = sources.add(
        research("Both [1, 2]. Neither [7]. One of them [2,9].", "https://b", "https://c")
    )
    assert result.output == "Both [2, 3]. Neither. One of them [3]."


def test_results_without_sources_pass_through_untouched():
    result = AgentResult(
        agent_type="risk", task_id="t2", output="Costs listed in [1].", confidence=0.5
    )
    assert SourceList().add(result) is result


def test_a_citation_to_a_source_that_does_not_exist_is_removed():
    text = "Demand rose [1]. Costs fell [4]. Both [1, 4] agree, see [12]."
    assert clean_citations(text, {1}) == "Demand rose [1]. Costs fell. Both [1] agree, see."


async def test_a_decision_ends_with_one_source_list_and_a_cited_write_up():
    llm = scripted_llm(
        Synthesis=lambda s, u: {
            "decision": "Launch in Q3 [1]. Margins hold [5].",
            "reasoning_chain": ["Demand is up [1]", "Invented [9]"],
        }
    )
    graph = build_graph(llm, fake_search).compile(checkpointer=InMemorySaver())
    state = await graph.ainvoke(initial_state("t", "Launch now?"), CONFIG)
    assert state["sources"] == [
        {
            "number": 1,
            "url": "https://example.com/r",
            "title": "Report",
            "reliability": "high",
            "why": "Official figures",
        }
    ]
    assert state["final_decision"] == "Launch in Q3 [1]. Margins hold."
    assert state["reasoning_chain"] == ["Demand is up [1]", "Invented"]
    prompt = llm.prompts("Synthesis")[0]
    assert "[1] Report (high reliability)" in prompt and "Demand is up [1]." in prompt


async def test_later_agents_are_told_what_the_numbers_mean():
    llm = scripted_llm()
    graph = build_graph(llm, fake_search).compile(checkpointer=InMemorySaver())
    await graph.ainvoke(initial_state("t", "Launch now?"), CONFIG)
    assert "point to sources" in llm.prompts("RiskFinding")[0]


async def test_a_decision_with_no_sources_waits_for_a_person():
    graph = build_graph(scripted_llm(), failing_search).compile(checkpointer=InMemorySaver())
    await graph.ainvoke(initial_state("t", "Launch now?"), CONFIG)
    snapshot = await graph.aget_state(CONFIG)
    assert snapshot.values["sources"] == []
    assert snapshot.interrupts[0].value["reasons"] == [
        "No web sources were found, so the research rests on the model's general knowledge"
    ]


def test_the_stored_decision_lists_its_sources(make_client):
    client = make_client()
    trace_id = client.post(
        "/api/v1/decisions/", json={"problem": "Should we launch this year?"}
    ).json()["trace_id"]
    with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
        while ws.receive_json()["event_type"] != "decision_stored":
            pass
    body = client.get(f"/api/v1/decisions/{trace_id}").json()
    assert [s["url"] for s in body["sources"]] == ["https://example.com/r"]
    assert body["sources"][0]["reliability"] == "high"
