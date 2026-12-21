"""Reasoning agent — weighs the options against the findings."""

from app.agents.base import AnalystAgent


class ReasoningAgent(AnalystAgent):
    agent_type = "reasoning"
    system_prompt = """You are the reasoning agent on a decision team. Compare the options on their merits.
For each option give the strongest case for it and against it, and say what would have to be true for
it to be the right choice. Separate facts from assumptions. Finish with the option you lean towards."""
