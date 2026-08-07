"""
Debate Protocol — runs structured multi-round argumentation between agents.

How it works:
  Round 1: each agent presents its position + top 3 supporting points
  Round 2: each agent must acknowledge the strongest opposing point,
           then present a rebuttal or concede
  Result:  structured debate transcript ready for the VotingMechanism
"""

from pydantic import BaseModel


class DebateArgument(BaseModel):
    agent_type: str
    round: int
    position: str           # "invest" | "don't invest" | etc.
    argument: str
    acknowledged_opposing_point: str | None = None   # required in round 2


class DebateTranscript(BaseModel):
    rounds: list[list[DebateArgument]]
    final_positions: dict[str, str]  # {agent_type: final_position}


class DebateProtocol:
    def __init__(self, num_rounds: int = 2):
        self.num_rounds = num_rounds

    async def run(self, agent_results: list[dict]) -> DebateTranscript:
        # TODO: for each round, call each agent LLM with the previous round's arguments
        # TODO: enforce the "must acknowledge opposing point" rule in round 2+
        # TODO: parse and validate structured output into DebateArgument objects
        raise NotImplementedError
