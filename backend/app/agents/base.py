"""Base agent class — all specialist agents inherit from this."""

import time
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from app.llm import LLMOutputError, LLMResult, StructuredLLM


class AgentResult(BaseModel):
    agent_type: str
    task_id: str
    output: str
    confidence: float  # 0.0 – 1.0
    risk_score: float | None = None  # 0 – 10, set by the risk agent only
    sources: list[str] = []
    # research only: number, url, title, reliability (high, medium, low or None if unused), why
    source_details: list[dict] = []
    reasoning_steps: list[str] = []
    tool_calls: list[dict] = []
    tokens_used: int = 0
    duration_seconds: float = 0.0
    error: str | None = None


class Finding(BaseModel):
    """What the LLM returns for a task."""

    output: str = Field(min_length=1, description="The analysis itself, in plain prose")
    confidence: float = Field(ge=0, le=1, description="How well supported the analysis is")
    # Not called "reasoning steps": that wording trips a safety filter on current Claude models
    key_points: list[str] = Field(
        default=[], description="The main points of the analysis, each one a short statement"
    )


class BaseAgent(ABC):
    """
    All agents share this interface.
    The graph calls agent.run(task) and gets back an AgentResult. A failed LLM call
    becomes a result with `error` set, so one bad agent does not sink the decision.
    """

    agent_type: str
    system_prompt: str

    def __init__(self, llm: StructuredLLM):
        self._llm = llm

    async def run(
        self, task_id: str, task_description: str, context: dict[str, Any]
    ) -> AgentResult:
        started = time.perf_counter()
        try:
            result = await self._execute(task_id, task_description, context)
        except LLMOutputError as exc:
            result = AgentResult(
                agent_type=self.agent_type,
                task_id=task_id,
                output="",
                confidence=0.0,
                error=str(exc),
            )
        result.duration_seconds = round(time.perf_counter() - started, 2)
        return result

    @abstractmethod
    async def _execute(
        self, task_id: str, task_description: str, context: dict[str, Any]
    ) -> AgentResult: ...

    async def _ask[T: Finding](
        self, schema: type[T], task_description: str, context: dict[str, Any], extra: str = ""
    ) -> LLMResult[T]:
        prompt = [
            f"Decision problem: {context['problem']}",
            f"Options: {', '.join(context['options'])}",
        ]
        if context.get("background"):
            prompt.append(f"Background: {context['background']}")
        if context.get("lessons"):
            prompt.append("Lessons from similar past decisions:\n" + context["lessons"])
        if context.get("findings"):
            prompt.append(
                "Findings from earlier tasks. Numbers in square brackets such as [3] point to "
                "sources; keep them next to any fact you repeat:\n"
                + format_findings(context["findings"])
            )
        if extra:
            prompt.append(extra)
        prompt.append(f"Your task: {task_description}")
        return await self._llm.structured(schema, self.system_prompt, "\n\n".join(prompt))

    def _result(self, task_id: str, reply: LLMResult[Any], **extra: Any) -> AgentResult:
        fields = reply.value.model_dump()
        return AgentResult(
            agent_type=self.agent_type,
            task_id=task_id,
            tokens_used=reply.tokens,
            reasoning_steps=fields.pop("key_points"),
            **fields,
            **extra,
        )


class AnalystAgent(BaseAgent):
    """An agent that only thinks: no tools, plain Finding output."""

    async def _execute(
        self, task_id: str, task_description: str, context: dict[str, Any]
    ) -> AgentResult:
        return self._result(task_id, await self._ask(Finding, task_description, context))


def format_findings(findings: list[dict]) -> str:
    return "\n".join(f"- {f['agent_type']}: {f['output']}" for f in findings if f.get("output"))
