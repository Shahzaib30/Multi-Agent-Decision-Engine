"""LLM wrapper — every model call in MADE goes through LLM.structured()."""

import json
from functools import lru_cache
from typing import Any, Protocol

from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.usage import record


class LLMOutputError(Exception):
    """The model did not return valid JSON for the requested schema, even after a retry."""


class LLMResult[T: BaseModel](BaseModel):
    value: T
    tokens: int


class StructuredLLM(Protocol):
    """What agents depend on. Tests pass a fake with the same method."""

    async def structured[T: BaseModel](
        self, schema: type[T], system: str, user: str
    ) -> LLMResult[T]: ...


class LLM:
    def __init__(self, model: Any):
        self._model = model

    async def structured[T: BaseModel](
        self, schema: type[T], system: str, user: str
    ) -> LLMResult[T]:
        """Ask for JSON matching `schema`. A bad reply is sent back once with the error."""
        messages: list[BaseMessage] = [
            SystemMessage(
                f"{system}\n\nReply with one JSON object that matches this JSON schema, "
                f"and nothing else:\n{json.dumps(schema.model_json_schema())}"
            ),
            HumanMessage(user),
        ]
        tokens = 0
        error: Exception | None = None
        for _ in range(2):
            reply = await self._model.ainvoke(messages)
            used, meta = reply.usage_metadata or {}, reply.response_metadata or {}
            tokens += used.get("total_tokens", 0)
            record(
                meta.get("model_name") or meta.get("model") or "unknown",
                used.get("input_tokens", 0),
                used.get("output_tokens", 0),
            )
            text = reply.text if isinstance(reply.text, str) else reply.text()
            stopped = (reply.response_metadata or {}).get("stop_reason")
            if stopped == "max_tokens":
                # Asking again would hit the same limit, so fail now with the real cause
                raise LLMOutputError(
                    f"The model ran out of output tokens before finishing its {schema.__name__}. "
                    "Raise LLM_MAX_TOKENS."
                )
            if stopped == "refusal":
                details = (reply.response_metadata or {}).get("stop_details") or {}
                category = details.get("category") or "no category given"
                raise LLMOutputError(
                    f"The model declined to answer this {schema.__name__} request "
                    f"(safety filter: {category})."
                )
            try:
                value = schema.model_validate_json(_extract_json(text))
                return LLMResult(value=value, tokens=tokens)
            except ValidationError as exc:
                error = exc
                messages += [
                    AIMessage(text),
                    HumanMessage(f"That reply was not valid: {exc}\nSend the corrected JSON only."),
                ]
        raise LLMOutputError(f"No valid {schema.__name__} from the model: {error}")


def _extract_json(text: str) -> str:
    """Drop anything around the outermost braces, such as a markdown code fence."""
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def make_llm(provider: str, model: str) -> LLM:
    settings = get_settings()
    api_key = getattr(settings, f"{provider}_api_key", "")
    if not api_key:
        raise RuntimeError(
            f"{provider.upper()}_API_KEY is not set. Add it to .env in the project root."
        )
    options: dict[str, Any] = {"max_tokens": settings.llm_max_tokens, "timeout": 120}
    if provider != "anthropic":
        # Current Claude models reject temperature; they are steered by effort instead
        options["temperature"] = settings.llm_temperature
    chat = init_chat_model(model, model_provider=provider, api_key=api_key, **options)
    if provider == "deepseek":
        chat = chat.bind(response_format={"type": "json_object"})
    return LLM(chat)


@lru_cache
def get_llm() -> LLM:
    settings = get_settings()
    return make_llm(settings.llm_provider, settings.llm_model)


def debater_llms() -> dict[str, LLM]:
    """The debaters given their own model in DEBATER_MODELS. The rest use get_llm()."""
    llms = {}
    for agent, spec in get_settings().debater_models.items():
        provider, _, model = spec.partition(":")
        llms[agent] = make_llm(provider, model)
    return llms
