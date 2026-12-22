"""Input and output tokens are counted per model, and priced."""

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel

from app.llm import LLM
from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from app.usage import add_usage, cost_usd, metering, record
from tests.fakes import FakeLLM, fake_search
from tests.scripted import scripted_llm


class Answer(BaseModel):
    capital: str


class Counting(FakeLLM):
    """A fake LLM that reports 7 input and 3 output tokens for every call."""

    async def structured(self, schema, system, user):
        record("claude-sonnet-5-5", 7, 3)
        return await super().structured(schema, system, user)


def counting() -> Counting:
    return Counting(**scripted_llm().handlers)


async def test_a_model_call_is_counted_by_model_and_direction():
    reply = AIMessage(
        content='{"capital": "Paris"}',
        response_metadata={"model_name": "claude-sonnet-5-5"},
        usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
    )
    with metering() as used:
        await LLM(GenericFakeChatModel(messages=iter([reply]))).structured(Answer, "s", "u")
    assert used == {"claude-sonnet-5-5": {"input_tokens": 10, "output_tokens": 5}}


def test_nothing_is_counted_outside_a_meter():
    record("claude-sonnet-5-5", 1, 1)  # must not raise


def test_usage_adds_up_across_models():
    first = {"a": {"input_tokens": 1, "output_tokens": 2}}
    second = {
        "a": {"input_tokens": 10, "output_tokens": 20},
        "b": {"input_tokens": 5, "output_tokens": 6},
    }
    assert add_usage(first, second) == {
        "a": {"input_tokens": 11, "output_tokens": 22},
        "b": {"input_tokens": 5, "output_tokens": 6},
    }
    assert first == {"a": {"input_tokens": 1, "output_tokens": 2}}  # inputs are not changed


def test_cost_uses_each_models_prices():
    usage = {"claude-sonnet-5-5": {"input_tokens": 1_000_000, "output_tokens": 100_000}}
    assert cost_usd(usage) == pytest.approx(2.00 + 1.00)
    dated = {"claude-opus-5-5-20260101": {"input_tokens": 500_000, "output_tokens": 0}}
    assert cost_usd(dated) == pytest.approx(2.00)


def test_cost_is_unknown_when_a_models_price_is_unknown():
    assert cost_usd({"mystery-model": {"input_tokens": 5, "output_tokens": 5}}) is None
    assert cost_usd({}) is None


async def test_a_decision_adds_up_the_usage_of_every_step():
    llm = counting()
    graph = build_graph(llm, fake_search).compile(checkpointer=InMemorySaver())
    state = await graph.ainvoke(
        initial_state("t1", "Should we launch now?"), {"configurable": {"thread_id": "t1"}}
    )
    calls = len(llm.calls)
    assert state["usage"] == {
        "claude-sonnet-5-5": {"input_tokens": 7 * calls, "output_tokens": 3 * calls}
    }


def test_a_stored_decision_shows_its_usage_and_cost(make_client):
    llm = counting()
    client = make_client(llm)
    trace_id = client.post(
        "/api/v1/decisions/", json={"problem": "Should we launch this year?"}
    ).json()["trace_id"]
    with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
        while ws.receive_json()["event_type"] != "decision_stored":
            pass
    body = client.get(f"/api/v1/decisions/{trace_id}").json()
    calls = len(llm.calls)
    assert body["token_usage"]["claude-sonnet-5-5"]["input_tokens"] == 7 * calls
    assert body["cost_usd"] == pytest.approx((7 * calls * 2 + 3 * calls * 10) / 1_000_000, abs=1e-4)
