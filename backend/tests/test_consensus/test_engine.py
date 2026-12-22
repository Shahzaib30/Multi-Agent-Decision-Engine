"""Consensus engine: debate, vote, and what happens when the vote is too close."""

from app.agents.base import AgentResult
from app.consensus.engine import ConsensusEngine, Resolution
from tests.fakes import FakeLLM, speaker

OPTIONS = ["Launch", "Wait"]
EVIDENCE = [
    AgentResult(agent_type="research", task_id="t1", output="Demand is up.", confidence=0.9)
]


def debate(system, user):
    return {"position": "Launch", "argument": "a", "acknowledged_opposing_point": "b"}


async def test_a_debater_votes_through_its_own_model():
    ballot = {"ranked_options": ["Launch", "Wait"], "confidence": 0.8}
    replies = {
        "Argument": debate,
        "Rebuttal": debate,
        "Challenge": lambda s, u: {"position": "Wait", "argument": "c"},
        "Ballot": lambda s, u: ballot,
    }
    shared, own = FakeLLM(**replies), FakeLLM(**replies)
    await ConsensusEngine(shared, voices={"risk": own}).run("Launch now?", ["Launch", "Wait"], [])
    assert len(own.prompts("Ballot")) == 1
    assert len(shared.prompts("Ballot")) == 2


def challenge(system, user):
    return {"position": "Wait", "argument": "c"}


def ballots(**by_agent):
    return lambda system, user: by_agent[speaker(system)]


CLEAR = ballots(
    reasoning={"ranked_options": ["Launch", "Wait"], "confidence": 0.9},
    risk={"ranked_options": ["Launch", "Wait"], "confidence": 0.9},
    critic={"ranked_options": ["Launch", "Wait"], "confidence": 0.9},
)
SPLIT = ballots(
    reasoning={"ranked_options": ["Launch", "Wait"], "confidence": 0.9},
    risk={"ranked_options": ["Wait", "Launch"], "confidence": 0.9},
    critic={"ranked_options": ["Wait", "Launch"], "confidence": 0.1},
)


async def test_a_clear_vote_settles_it():
    llm = FakeLLM(Argument=debate, Rebuttal=debate, Challenge=challenge, Ballot=CLEAR)
    outcome = await ConsensusEngine(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert outcome.tally.winner == "Launch"
    assert outcome.resolution is Resolution.DECISIVE
    assert len(outcome.transcript.rounds) == 2


async def test_a_close_vote_gets_one_tiebreak_round_then_a_revote():
    votes = iter([SPLIT] * 3 + [CLEAR] * 3)
    llm = FakeLLM(
        Argument=debate, Rebuttal=debate, Challenge=challenge, Ballot=lambda s, u: next(votes)(s, u)
    )
    outcome = await ConsensusEngine(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert outcome.resolution is Resolution.TIEBREAK
    assert len(outcome.transcript.rounds) == 3
    assert outcome.tally.winner == "Launch"


async def test_a_vote_that_stays_close_is_escalated_to_a_human():
    llm = FakeLLM(Argument=debate, Rebuttal=debate, Challenge=challenge, Ballot=SPLIT)
    outcome = await ConsensusEngine(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert outcome.resolution is Resolution.ESCALATED


async def test_a_partial_ranking_is_completed_with_the_missing_options():
    partial = ballots(
        reasoning={"ranked_options": ["Launch"], "confidence": 0.9},
        risk={"ranked_options": ["Launch", "Launch"], "confidence": 0.9},
        critic={"ranked_options": ["Launch", "Wait"], "confidence": 0.9},
    )
    llm = FakeLLM(Argument=debate, Rebuttal=debate, Challenge=challenge, Ballot=partial)
    outcome = await ConsensusEngine(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert all(b.ranked_options == ["Launch", "Wait"] for b in outcome.ballots)


async def test_progress_is_reported_as_it_happens():
    seen = []
    llm = FakeLLM(Argument=debate, Rebuttal=debate, Challenge=challenge, Ballot=CLEAR)
    await ConsensusEngine(llm).run(
        "Launch now?",
        OPTIONS,
        EVIDENCE,
        emit=lambda kind, agent, payload: seen.append((kind, agent)),
    )
    assert seen.count(("debate_round", "risk")) == 2
    assert seen.count(("vote_cast", "risk")) == 1
