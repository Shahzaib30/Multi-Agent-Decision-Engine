"""Task Decomposer — breaks a problem into options to choose from and a DAG of sub-tasks."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.llm import LLMResult, StructuredLLM

TaskType = Literal["research", "reasoning", "risk", "critic"]


class SubTask(BaseModel):
    task_id: str
    type: TaskType
    description: str
    depends_on: list[str] = []   # task_ids that must complete first


class DecisionPlan(BaseModel):
    options: list[str] = Field(min_length=2, max_length=4)
    tasks: list[SubTask] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def _must_be_executable(self) -> "DecisionPlan":
        # Checked here so a bad plan goes back to the LLM for its one retry
        execution_waves(self.tasks)
        return self


class InvalidPlanError(ValueError):
    """The plan cannot be executed: cycle, unknown dependency or duplicate id."""


def execution_waves(tasks: list[SubTask]) -> list[list[SubTask]]:
    """Group tasks into waves. Tasks in one wave are independent and run concurrently."""
    by_id = {t.task_id: t for t in tasks}
    if len(by_id) != len(tasks):
        raise InvalidPlanError("duplicate task_id in plan")
    for t in tasks:
        for dep in t.depends_on:
            if dep not in by_id:
                raise InvalidPlanError(f"task '{t.task_id}' depends on unknown task '{dep}'")

    waves: list[list[SubTask]] = []
    done: set[str] = set()
    while len(done) < len(tasks):
        wave = [t for t in tasks if t.task_id not in done and done.issuperset(t.depends_on)]
        if not wave:
            raise InvalidPlanError("plan has a dependency cycle")
        waves.append(wave)
        done.update(t.task_id for t in wave)
    return waves


SYSTEM_PROMPT = """You plan how a team of AI analysts will work through a decision.

1. List 2 to 4 distinct options the decision maker could choose. Each option is a short phrase
   that stands on its own, such as "Launch in Q3 with a pilot city". Options must be mutually
   exclusive. If the problem is a yes/no question, use one option for each answer.
2. Break the analysis into 3 to 5 tasks with ids t1, t2, and so on. Types:
   - research: find facts and figures on the web
   - reasoning: weigh the options using the research
   - risk: identify what could go wrong and score it
   - critic: look for gaps and weak assumptions in earlier tasks
   Put research first. Use depends_on when a task needs another task's output. Leave it empty
   when it does not, so tasks can run in parallel."""


class TaskDecomposer:
    def __init__(self, llm: StructuredLLM):
        self._llm = llm

    async def decompose(self, problem: str, context: dict) -> LLMResult[DecisionPlan]:
        user = f"Problem: {problem}"
        if context:
            user += f"\n\nContext: {context}"
        result = await self._llm.structured(DecisionPlan, SYSTEM_PROMPT, user)
        plan = result.value
        if not any(t.type == "risk" for t in plan.tasks):
            # The human gate needs a risk score, so every plan gets a risk task
            plan.tasks.append(
                SubTask(
                    task_id="risk-check",
                    type="risk",
                    description="Assess the main risks of each option and score the overall risk.",
                    depends_on=[t.task_id for t in plan.tasks],
                )
            )
        return result
