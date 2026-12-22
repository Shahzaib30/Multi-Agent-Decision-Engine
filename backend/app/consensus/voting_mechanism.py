"""
Voting Mechanism — agents vote on decision options after the debate.

Strategies:
  - majority_vote:    count of first choices
  - borda_count:      rank-based (first of N options = N points, last = 1)
  - confidence_borda: borda points multiplied by each agent's confidence
"""

from collections import defaultdict
from enum import StrEnum

from pydantic import BaseModel

DECISIVE_MARGIN = 0.15  # winner must lead the runner-up by 15% of its own score


class VotingStrategy(StrEnum):
    MAJORITY = "majority_vote"
    BORDA = "borda_count"
    CONFIDENCE_BORDA = "confidence_borda"


class VoteBallot(BaseModel):
    agent_type: str
    ranked_options: list[str]  # most preferred → least preferred
    confidence: float  # agent's confidence in its top choice, 0–1


class VoteTally(BaseModel):
    winner: str
    scores: dict[str, float]
    strategy_used: VotingStrategy
    confidence: float
    is_decisive: bool  # False → the consensus engine runs a tiebreak round


class VotingMechanism:
    def __init__(self, strategy: VotingStrategy = VotingStrategy.CONFIDENCE_BORDA):
        self.strategy = strategy

    def tally(self, ballots: list[VoteBallot]) -> VoteTally:
        if not ballots:
            raise ValueError("no ballots to tally")

        scores: dict[str, float] = defaultdict(float)
        for ballot in ballots:
            top = len(ballot.ranked_options)
            for rank, option in enumerate(ballot.ranked_options):
                scores[option] += self._points(ballot, rank, top)

        ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        winner, best = ordered[0]
        runner_up = ordered[1][1] if len(ordered) > 1 else 0.0
        return VoteTally(
            winner=winner,
            scores=dict(scores),
            strategy_used=self.strategy,
            confidence=_confidence(winner, ballots),
            is_decisive=best > 0 and (best - runner_up) / best >= DECISIVE_MARGIN,
        )

    def _points(self, ballot: VoteBallot, rank: int, top: int) -> float:
        if self.strategy is VotingStrategy.MAJORITY:
            return 1.0 if rank == 0 else 0.0
        points = float(top - rank)
        return (
            points * ballot.confidence
            if self.strategy is VotingStrategy.CONFIDENCE_BORDA
            else points
        )


def _confidence(winner: str, ballots: list[VoteBallot]) -> float:
    """Half how many agents picked the winner first, half how sure those agents were."""
    supporters = [b.confidence for b in ballots if b.ranked_options[0] == winner]
    if not supporters:
        return 0.0
    agreement = len(supporters) / len(ballots)
    return round(0.5 * agreement + 0.5 * sum(supporters) / len(supporters), 3)
