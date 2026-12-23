"""Memory: lessons from past decisions whose real outcome was recorded."""

from langgraph.checkpoint.memory import InMemorySaver

from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from app.platform.memory import Memory, most_similar
from tests.fakes import FakeLLM, broken, fake_search
from tests.scripted import scripted_llm

PRICING = {
    "id": "a",
    "problem": "Should we raise the price of the Pro plan by 20 percent?",
    "decision": "Raise it for new customers only.",
    "outcome": "Churn stayed flat and revenue rose 11 percent.",
}
HIRING = {
    "id": "b",
    "problem": "Should we hire a second backend engineer this quarter?",
    "decision": "Hire.",
    "outcome": "Took five months to fill the role.",
}
NEW = "Should we raise the price of the Team plan in March?"


def loader(*past):
    async def load() -> list[dict]:
        return list(past)

    return load


def lessons(*numbers):
    return lambda s, u: {
        "lessons": [{"number": n, "lesson": "Protect existing customers."} for n in numbers]
    }


def test_similar_questions_are_found_and_unrelated_ones_are_not():
    assert most_similar(NEW, [HIRING, PRICING]) == [PRICING]


def test_common_words_alone_do_not_make_a_match():
    assert most_similar("Should we move the office this year?", [PRICING, HIRING]) == []


def test_the_closest_matches_come_first_and_the_list_is_capped():
    near = {
        **PRICING,
        "id": "near",
        "problem": "Should we raise the price of the Team plan in April?",
    }
    found = most_similar(NEW, [PRICING, near, HIRING], limit=1)
    assert [p["id"] for p in found] == ["near"]


async def test_nothing_similar_means_no_model_call():
    llm = FakeLLM()
    assert await Memory(llm, loader(HIRING)).recall(NEW) == ([], 0)
    assert llm.calls == []


async def test_a_relevant_past_decision_becomes_a_lesson():
    llm = FakeLLM(Lessons=lessons(1))
    found, tokens = await Memory(llm, loader(HIRING, PRICING)).recall(NEW)
    assert found == [
        {
            "decision_id": "a",
            "problem": PRICING["problem"],
            "outcome": PRICING["outcome"],
            "lesson": "Protect existing customers.",
        }
    ]
    assert tokens == 10
    prompt = llm.prompts("Lessons")[0]
    assert "Churn stayed flat" in prompt and "Took five months" not in prompt


async def test_the_model_may_decide_nothing_applies():
    llm = FakeLLM(Lessons=lessons())
    assert await Memory(llm, loader(PRICING)).recall(NEW) == ([], 10)


async def test_a_lesson_for_a_decision_that_was_not_offered_is_dropped():
    llm = FakeLLM(Lessons=lessons(1, 7))
    found, _ = await Memory(llm, loader(PRICING)).recall(NEW)
    assert [f["decision_id"] for f in found] == ["a"]


async def test_a_failing_memory_does_not_stop_the_decision():
    assert await Memory(FakeLLM(Lessons=broken), loader(PRICING)).recall(NEW) == ([], 0)


async def test_a_database_error_while_remembering_does_not_stop_the_decision():
    async def down() -> list[dict]:
        raise ConnectionError("database is down")

    assert await Memory(FakeLLM(), down).recall(NEW) == ([], 0)


async def test_lessons_reach_the_plan_the_agents_and_the_write_up():
    llm = scripted_llm(Lessons=lessons(1))
    graph = build_graph(llm, fake_search, past=loader(PRICING)).compile(
        checkpointer=InMemorySaver()
    )
    state = await graph.ainvoke(initial_state("t", NEW), {"configurable": {"thread_id": "t"}})
    assert [x["decision_id"] for x in state["lessons"]] == ["a"]
    for schema in ("DecisionPlan", "RiskFinding", "Argument", "Synthesis"):
        assert "Protect existing customers." in llm.prompts(schema)[0], schema
    assert state["tokens_used"] == 160  # the usual 150 and one memory call


async def test_without_past_decisions_the_run_is_unchanged():
    llm = scripted_llm()
    graph = build_graph(llm, fake_search, past=loader()).compile(checkpointer=InMemorySaver())
    state = await graph.ainvoke(initial_state("t", NEW), {"configurable": {"thread_id": "t"}})
    assert state["lessons"] == [] and state["tokens_used"] == 150


def test_a_recorded_outcome_teaches_the_next_similar_decision(make_client):
    client = make_client(scripted_llm(Lessons=lessons(1)))

    def decide(problem: str) -> dict:
        trace_id = client.post("/api/v1/decisions/", json={"problem": problem}).json()["trace_id"]
        with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
            while ws.receive_json()["event_type"] != "decision_stored":
                pass
        return client.get(f"/api/v1/decisions/{trace_id}").json()

    first = decide(PRICING["problem"])
    assert first["lessons"] == []  # nothing to learn from yet
    client.post(f"/api/v1/decisions/{first['id']}/outcome", json={"outcome": PRICING["outcome"]})

    second = decide(NEW)
    assert second["lessons"] == [
        {
            "decision_id": first["id"],
            "problem": PRICING["problem"],
            "outcome": PRICING["outcome"],
            "lesson": "Protect existing customers.",
        }
    ]
