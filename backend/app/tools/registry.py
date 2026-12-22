"""
Tool Registry — central catalog of typed tools available to all agents.
Every tool has a name, description, JSON Schema for inputs, and a callable.
"""

from collections.abc import Callable

from pydantic import BaseModel


class ToolDefinition(BaseModel):
    name: str
    description: str
    input_schema: dict  # JSON Schema
    cost_per_call: float = 0.0
    rate_limit_per_minute: int = 60


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, tuple[ToolDefinition, Callable]] = {}

    def register(self, definition: ToolDefinition, handler: Callable) -> None:
        self._tools[definition.name] = (definition, handler)

    def get(self, name: str) -> Callable:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not found in registry")
        _, handler = self._tools[name]
        return handler

    def list_tools(self) -> list[ToolDefinition]:
        return [defn for defn, _ in self._tools.values()]
