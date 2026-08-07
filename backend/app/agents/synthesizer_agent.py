"""Synthesizer_agent — see base.py for the interface contract."""

from app.agents.base import BaseAgent, AgentResult


class Synthesizer_agent(BaseAgent):
    def __init__(self):
        super().__init__()
        self.agent_type = "synthesizer"

    def _build_system_prompt(self) -> str:
        # TODO: write the detailed persona and instructions for this agent
        return "TODO: add system prompt"

    async def run(self, task_id: str, task_description: str, context: dict) -> AgentResult:
        # TODO: implement the core logic for this agent
        raise NotImplementedError
