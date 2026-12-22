"""MasterOrchestrator: what ends up in the database, and recovery after a crash."""

import asyncio

from langgraph.checkpoint.memory import InMemorySaver

from app.communication.message_bus import EventBus
from app.orchestration.master_orchestrator import MasterOrchestrator
from tests.fakes import broken, fake_search
from tests.scripted import scripted_llm


def orchestrator(store, llm, saver=None) -> MasterOrchestrator:
    return MasterOrchestrator(llm, fake_search, saver or InMemorySaver(), store, EventBus())


async def test_a_finished_decision_is_stored_with_its_full_trail(store):
    await store.create("d1", "Launch now?", {})
    await orchestrator(store, scripted_llm()).run("d1", "Launch now?")
    d = await store.get("d1")
    assert (d.status, d.final_decision, d.risk_score) == ("completed", "Launch in Q3.", 3.0)
    assert d.total_tokens_used == 140
    assert len(d.debate_transcript) == 6
    assert [t.status for t in d.task_executions] == ["completed"] * 3
    assert d.agent_results[0].sources == ["https://example.com/r"]
    assert d.completed_at is not None


async def test_a_failed_run_stores_the_error(store):
    await store.create("d1", "Launch now?", {})
    await orchestrator(store, scripted_llm(DecisionPlan=broken)).run("d1", "Launch now?")
    d = await store.get("d1")
    assert d.status == "failed"
    assert "nonsense" in d.error_message


async def test_watchers_hear_about_a_failure_even_when_the_database_is_down(store):
    class DatabaseDown:
        async def fail(self, trace_id, message):
            raise ConnectionError("database is down")

    o = orchestrator(DatabaseDown(), scripted_llm(DecisionPlan=broken))
    await asyncio.gather(o.run("d1", "Launch now?"), return_exceptions=True)
    async with asyncio.timeout(1):
        events = [e.event_type async for e in o.bus.subscribe("d1")]
    assert events[-1] == "error"


async def test_a_paused_run_opens_a_review_and_approval_completes_it(store):
    await store.create("d1", "Launch now?", {})
    o = orchestrator(store, scripted_llm(risk_score=9))
    await o.run("d1", "Launch now?")
    d = await store.get("d1")
    assert (d.status, d.final_decision) == ("awaiting_human", "Launch in Q3.")
    assert d.human_gate_reviews[0].outcome is None

    assert await store.claim_review("d1", True, "fine", "sam") is True
    await o.resume("d1", True, "fine")
    d = await store.get("d1")
    assert (d.status, d.human_approved) == ("completed", True)
    assert (d.human_gate_reviews[0].outcome, d.human_gate_reviews[0].reviewer_id) == (
        "approved",
        "sam",
    )


async def test_only_one_reviewer_can_claim_a_review(store):
    await store.create("d1", "Launch now?", {})
    await orchestrator(store, scripted_llm(risk_score=9)).run("d1", "Launch now?")
    assert await store.claim_review("d1", True, "", "a") is True
    assert await store.claim_review("d1", False, "", "b") is False


async def test_a_decision_rejected_twice_ends_as_rejected(store):
    await store.create("d1", "Launch now?", {})
    o = orchestrator(store, scripted_llm(risk_score=9))
    await o.run("d1", "Launch now?")
    for _ in range(2):
        await store.claim_review("d1", False, "no", "sam")
        await o.resume("d1", False, "no")
    d = await store.get("d1")
    assert d.status == "rejected"
    assert len(d.human_gate_reviews) == 2


async def test_a_run_cut_off_by_a_crash_continues_from_its_last_step(store):
    reached_debate, never = asyncio.Event(), asyncio.Event()

    class HangsInDebate:
        def __init__(self, llm):
            self.llm = llm

        async def structured(self, schema, system, user):
            if schema.__name__ == "Argument":
                reached_debate.set()
                await never.wait()
            return await self.llm.structured(schema, system, user)

    saver = InMemorySaver()
    await store.create("d1", "Launch now?", {})
    crashed = asyncio.create_task(
        orchestrator(store, HangsInDebate(scripted_llm()), saver).run("d1", "Launch now?")
    )
    await reached_debate.wait()
    crashed.cancel()
    await asyncio.gather(crashed, return_exceptions=True)
    assert (await store.get("d1")).status == "processing"

    llm = scripted_llm()
    restarted = orchestrator(store, llm, saver)
    await restarted.recover()
    await restarted.wait_idle()
    assert (await store.get("d1")).status == "completed"
    assert llm.prompts("DecisionPlan") == []  # planning and agents were not paid for twice
    assert llm.prompts("Finding") == []


async def test_a_run_that_died_before_its_first_step_is_marked_failed(store):
    await store.create("d1", "Launch now?", {})
    o = orchestrator(store, scripted_llm())
    await o.recover()
    await o.wait_idle()
    assert (await store.get("d1")).status == "failed"
