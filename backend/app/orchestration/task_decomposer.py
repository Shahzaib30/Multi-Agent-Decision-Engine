"""Task Decomposer — breaks a problem into a DAG of atomic sub-tasks."""

from pydantic import BaseModel
from app.config import get_settings

# TODO: use structured LLM output (Anthropic tool_use / JSON mode)
# to decompose the problem string into a validated list of SubTask objects.

class SubTask(BaseModel):
    task_id: str
    type: str            # "research" | "reasoning" | "risk" | "critic" | "synthesize"
    description: str
    depends_on: list[str] = []  # task_ids that must complete first
    parallel: bool = True

class TaskDecomposer:
    async def decompose(self, problem: str, context: dict) -> list[SubTask]:
        # TODO: call LLM with structured output schema = list[SubTask]
        # TODO: validate that dependency graph has no cycles
        # TODO: estimate parallel vs sequential execution order
        raise NotImplementedError
