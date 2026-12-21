"""VotingMechanism: strategies, decisiveness and the confidence score."""

import pytest

from app.consensus.voting_mechanism import VoteBallot, VotingMechanism, VotingStrategy


def ballot(agent: str, ranking: list[str], confidence: float = 0.8) -> VoteBallot:
    return VoteBallot(agent_type=agent, ranked_options=ranking, confidence=confidence)


def test_majority_counts_only_first_choices():
    tally = VotingMechanism(VotingStrategy.MAJORITY).tally(
        [ballot("a", ["x", "y"]), ballot("b", ["x", "y"]), ballot("c", ["y", "x"])]
    )
    assert tally.winner == "x"
    assert tally.scores == {"x": 2.0, "y": 1.0}


def test_borda_rewards_broad_second_choice_support():
    # x has the most first choices, y is nobody's last choice
    ballots = [
        ballot("a", ["x", "y", "z"]),
        ballot("b", ["x", "y", "z"]),
        ballot("c", ["y", "z", "x"]),
        ballot("d", ["z", "y", "x"]),
        ballot("e", ["y", "z", "x"]),
    ]
    tally = VotingMechanism(VotingStrategy.BORDA).tally(ballots)
    assert tally.scores == {"x": 9.0, "y": 12.0, "z": 9.0}
    assert tally.winner == "y"


def test_confidence_borda_lets_a_sure_agent_outweigh_an_unsure_one():
    ballots = [ballot("a", ["x", "y"], 0.9), ballot("b", ["y", "x"], 0.3)]
    tally = VotingMechanism(VotingStrategy.CONFIDENCE_BORDA).tally(ballots)
    assert tally.winner == "x"
    assert tally.scores["x"] == pytest.approx(0.9 * 2 + 0.3 * 1)


def test_narrow_margin_is_not_decisive():
    ballots = [ballot("a", ["x", "y"], 0.80), ballot("b", ["y", "x"], 0.78)]
    assert VotingMechanism().tally(ballots).is_decisive is False


def test_unanimous_vote_is_decisive_with_high_confidence():
    ballots = [ballot(a, ["x", "y"], 0.9) for a in ("a", "b", "c")]
    tally = VotingMechanism().tally(ballots)
    assert tally.is_decisive is True
    assert tally.confidence == pytest.approx(0.95)


def test_confidence_drops_when_agents_split():
    ballots = [
        ballot("a", ["x", "y"], 0.8),
        ballot("b", ["x", "y"], 0.8),
        ballot("c", ["y", "x"], 0.8),
    ]
    # 0.5 * (2 of 3 agree) + 0.5 * (0.8 mean confidence of the supporters)
    assert VotingMechanism().tally(ballots).confidence == pytest.approx(0.733, abs=1e-3)


def test_no_ballots_is_an_error():
    with pytest.raises(ValueError, match="no ballots"):
        VotingMechanism().tally([])
