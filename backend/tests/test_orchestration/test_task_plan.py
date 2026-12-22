"""Task plans: validation and the order tasks run in."""

import pytest
from pydantic import ValidationError

from app.orchestration.task_decomposer import (
    DecisionPlan,
    InvalidPlanError,
    SubTask,
    TaskDecomposer,
    execution_waves,
)
from tests.fakes import FakeLLM


def task(task_id: str, *deps: str, type: str = "research") -> SubTask:
    return SubTask(task_id=task_id, type=type, description=task_id, depends_on=list(deps))


def ids(waves: list[list[SubTask]]) -> list[list[str]]:
    return [[t.task_id for t in wave] for wave in waves]


def test_independent_tasks_share_one_wave():
    assert ids(execution_waves([task("a"), task("b")])) == [["a", "b"]]


def test_a_task_waits_for_everything_it_depends_on():
    plan = [task("c", "a", "b"), task("a"), task("b", "a")]
    assert ids(execution_waves(plan)) == [["a"], ["b"], ["c"]]


def test_cycle_is_rejected():
    with pytest.raises(InvalidPlanError, match="cycle"):
        execution_waves([task("a", "b"), task("b", "a")])


def test_unknown_dependency_is_rejected():
    with pytest.raises(InvalidPlanError, match="ghost"):
        execution_waves([task("a", "ghost")])


def test_a_plan_that_cannot_run_fails_schema_validation_so_the_llm_retries():
    with pytest.raises(ValidationError, match="ghost"):
        DecisionPlan(options=["x", "y"], tasks=[task("a", "ghost")])


async def test_a_plan_without_a_risk_task_gets_one():
    plan = {"options": ["x", "y"], "tasks": [task("a").model_dump()]}
    result = await TaskDecomposer(FakeLLM(DecisionPlan=lambda s, u: plan)).decompose("p", {})
    assert [(t.type, t.depends_on) for t in result.value.tasks] == [
        ("research", []),
        ("risk", ["a"]),
    ]


def test_duplicate_task_ids_are_rejected():
    with pytest.raises(InvalidPlanError, match="duplicate"):
        execution_waves([task("a"), task("a")])
