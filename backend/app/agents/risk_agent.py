"""Risk agent — scores how badly this decision could go wrong."""

from typing import Any

from pydantic import Field

from app.agents.base import AgentResult, BaseAgent, Finding


class RiskFinding(Finding):
    risk_score: float = Field(ge=0, le=10, description="Overall risk of acting on this decision")


class RiskAgent(BaseAgent):
    agent_type = "risk"
    system_prompt = """You are the risk agent on a decision team. Identify what could go wrong with each option,
how likely it is, how bad it would be, and whether it can be undone.
Score the overall risk of the decision from 0 to 10:
0-3 small and reversible, 4-6 real cost if wrong, 7-8 serious or hard to reverse, 9-10 could do lasting
harm to people or sink the organisation. Do not inflate the score: most everyday choices are under 5."""

    async def _execute(
        self, task_id: str, task_description: str, context: dict[str, Any]
    ) -> AgentResult:
        return self._result(task_id, await self._ask(RiskFinding, task_description, context))
