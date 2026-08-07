"""Base agent class — all specialist agents inherit from this."""

from abc import ABC, abstractmethod
from pydantic import BaseModel
from app.config import get_settings


class AgentResult(BaseModel):
    agent_type: str
    task_id: str
    output: str
    confidence: float           # 0.0 – 1.0
    sources: list[str] = []
    reasoning_steps: list[str] = []
    tool_calls: list[dict] = []
    error: str | None = None


class BaseAgent(ABC):
    """
    All agents share this interface.
    The Orchestrator calls agent.run(task) and gets back an AgentResult.
    """

    def __init__(self):
        self.settings = get_settings()
        self.agent_type: str = "base"

    @abstractmethod
    async def run(self, task_id: str, task_description: str, context: dict) -> AgentResult:
        """Execute the task and return a structured result."""
        ...

    def _build_system_prompt(self) -> str:
        """Override in subclasses to return the agent's persona + instructions."""
        return "You are a helpful AI assistant."
