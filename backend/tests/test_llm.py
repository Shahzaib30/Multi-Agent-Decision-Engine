"""LLM wrapper: JSON in, validated Pydantic object out."""

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from pydantic import BaseModel

from app.llm import LLM, LLMOutputError


class Answer(BaseModel):
    choice: str
    score: float


def llm_replying(*replies: str) -> LLM:
    usage = {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    messages = [AIMessage(content=r, usage_metadata=usage) for r in replies]
    return LLM(GenericFakeChatModel(messages=iter(messages)))


async def test_returns_the_parsed_object_and_token_count():
    result = await llm_replying('{"choice": "x", "score": 0.5}').structured(Answer, "sys", "user")
    assert result.value == Answer(choice="x", score=0.5)
    assert result.tokens == 15


async def test_accepts_json_inside_a_code_fence():
    fence = "```"
    reply = f'{fence}json\n{{"choice": "x", "score": 1}}\n{fence}'
    result = await llm_replying(reply).structured(Answer, "sys", "user")
    assert result.value.choice == "x"


async def test_retries_once_when_the_reply_does_not_match_the_schema():
    llm = llm_replying('{"choice": "x"}', '{"choice": "y", "score": 1}')
    result = await llm.structured(Answer, "sys", "user")
    assert result.value.choice == "y"
    assert result.tokens == 30


async def test_gives_up_after_the_retry():
    with pytest.raises(LLMOutputError, match="Answer"):
        await llm_replying("not json", "still not json").structured(Answer, "sys", "user")


async def test_running_out_of_output_tokens_is_reported_as_that_and_not_retried():
    # A model that spends its whole limit on thinking returns no text at all
    cut_off = AIMessage(
        content="",
        response_metadata={"stop_reason": "max_tokens"},
        usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
    )
    model = GenericFakeChatModel(messages=iter([cut_off, cut_off]))
    with pytest.raises(LLMOutputError, match="LLM_MAX_TOKENS"):
        await LLM(model).structured(Answer, "sys", "user")
    assert next(model.messages) is cut_off  # the second reply was never asked for


async def test_a_refusal_is_reported_as_a_refusal():
    refused = AIMessage(content="", response_metadata={"stop_reason": "refusal"})
    with pytest.raises(LLMOutputError, match="declined"):
        await LLM(GenericFakeChatModel(messages=iter([refused]))).structured(Answer, "sys", "user")


async def test_a_refusal_names_its_category():
    refused = AIMessage(
        content="",
        response_metadata={
            "stop_reason": "refusal",
            "stop_details": {"type": "refusal", "category": "reasoning_extraction"},
        },
    )
    with pytest.raises(LLMOutputError, match="reasoning_extraction"):
        await LLM(GenericFakeChatModel(messages=iter([refused]))).structured(Answer, "sys", "user")


def test_the_default_output_limit_leaves_room_for_thinking():
    from app.config import Settings

    assert Settings(_env_file=None).llm_max_tokens >= 16000


def test_debaters_get_the_models_named_in_settings(monkeypatch):
    from app import llm
    from app.config import Settings

    made = []
    settings = Settings(_env_file=None, debater_models={"risk": "anthropic:claude-opus-5-5"})
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    monkeypatch.setattr(llm, "make_llm", lambda provider, model: made.append((provider, model)))
    assert list(llm.debater_llms()) == ["risk"]
    assert made == [("anthropic", "claude-opus-5-5")]


def test_no_debater_has_its_own_model_by_default():
    from app.config import Settings

    assert Settings(_env_file=None).debater_models == {}


def built_with(monkeypatch, provider: str) -> dict:
    """The arguments get_llm() passes to langchain for a provider."""
    from app import llm
    from app.config import Settings

    seen: dict = {}

    def fake_init(model, **kwargs):
        seen.update(kwargs)
        return GenericFakeChatModel(messages=iter([]))

    settings = Settings(
        _env_file=None, llm_provider=provider, anthropic_api_key="k", deepseek_api_key="k"
    )
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    monkeypatch.setattr(llm, "init_chat_model", fake_init)
    llm.get_llm.cache_clear()
    llm.get_llm()
    llm.get_llm.cache_clear()
    return seen


def test_claude_is_not_sent_a_temperature(monkeypatch):
    # Current Claude models reject sampling parameters with a 400
    assert "temperature" not in built_with(monkeypatch, "anthropic")


def test_deepseek_keeps_its_temperature(monkeypatch):
    assert built_with(monkeypatch, "deepseek")["temperature"] == 0.1
