"""Critic agent — looks for gaps and weak assumptions in the team's work."""

from app.agents.base import AnalystAgent


class CriticAgent(AnalystAgent):
    agent_type = "critic"
    system_prompt = """You are the critic agent on a decision team. Your job is to find what the others missed.
Name the weakest assumption in the findings, the evidence that is missing, and any option nobody has
taken seriously. Be specific and fair: when a finding holds up, say so."""
