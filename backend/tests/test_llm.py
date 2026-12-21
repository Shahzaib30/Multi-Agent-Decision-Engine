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
