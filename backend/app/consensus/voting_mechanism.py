"""
Voting Mechanism — agents vote on decision candidates after the debate.

Supported strategies:
  - majority_vote: simple count of most-chosen option
  - borda_count: rank-based scoring (most preferred = N points, least = 1)
  - expertise_borda: borda weighted by each agent's historical accuracy on this problem type
"""

from enum import Enum
from pydantic import BaseModel


class VotingStrategy(str, Enum):
    MAJORITY = "majority_vote"
    BORDA = "borda_count"
    EXPERTISE_BORDA = "expertise_borda"


class VoteBallot(BaseModel):
    agent_type: str
    ranked_options: list[str]   # most preferred → least preferred
    confidence: float           # agent's confidence in its top choice


class VoteTally(BaseModel):
    winner: str
    scores: dict[str, float]
    strategy_used: VotingStrategy
    confidence: float
    is_decisive: bool           # False if margin < threshold → triggers ConflictResolver


class VotingMechanism:
    def __init__(self, strategy: VotingStrategy = VotingStrategy.EXPERTISE_BORDA):
        self.strategy = strategy

    async def tally(self, ballots: list[VoteBallot]) -> VoteTally:
        # TODO: implement each voting strategy
        # TODO: calculate aggregate confidence score
        # TODO: flag as non-decisive if winner margin < 15%
        raise NotImplementedError
