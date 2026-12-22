"""Debate protocol: positions, forced acknowledgment, dropouts."""

import pytest

from app.agents.base import AgentResult
from app.consensus.debate_protocol import DebateProtocol
from tests.fakes import FakeLLM, broken, speaker

OPTIONS = ["Launch", "Wait"]
EVIDENCE = [
    AgentResult(agent_type="research", task_id="t1", output="Demand is up.", confidence=0.9)
]


def argue(**positions: str):
    return lambda system, user: {
        "position": positions[speaker(system)],
        "argument": f"{speaker(system)} says so",
    }


def rebut(**positions: str):
    return lambda system, user: {
        "position": positions[speaker(system)],
        "argument": f"{speaker(system)} rebuts",
        "acknowledged_opposing_point": "Fair point on cost",
    }


AGREE = {"reasoning": "Launch", "risk": "Launch", "critic": "Launch"}


def challenge(system, user):
    return {"position": "Wait", "argument": "Waiting a quarter costs little"}


SPLIT = {"reasoning": "Launch", "risk": "Wait", "critic": "Wait"}


async def test_a_debater_can_speak_through_its_own_model():
    shared = FakeLLM(Argument=argue(**SPLIT), Rebuttal=rebut(**SPLIT))
    own = FakeLLM(Argument=argue(**SPLIT), Rebuttal=rebut(**SPLIT))
    await DebateProtocol(shared, voices={"risk": own}).run("Launch now?", OPTIONS, EVIDENCE)
    assert [speaker(system) for _, system, _ in own.calls] == ["risk", "risk"]
    assert sorted(speaker(system) for _, system, _ in shared.calls) == [
        "critic",
        "critic",
        "reasoning",
        "reasoning",
    ]


async def test_a_debater_argues_from_evidence_only_it_has():
    llm = FakeLLM(Argument=argue(**SPLIT), Rebuttal=rebut(**SPLIT))
    secret = "Three rivals failed in 2025."
    await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE, private={"risk": secret})
    saw = {(speaker(system), secret in user) for _, system, user in llm.calls}
    assert saw == {("risk", True), ("reasoning", False), ("critic", False)}


async def test_the_challenger_can_use_its_own_evidence():
    llm = FakeLLM(Argument=argue(**AGREE), Challenge=challenge, Rebuttal=rebut(**AGREE))
    private = {"critic": "A cheaper rival launches in May."}
    await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE, private=private)
    assert "A cheaper rival launches in May." in llm.prompts("Challenge")[0]


def test_a_model_for_an_unknown_debater_is_refused():
    with pytest.raises(ValueError, match="judge"):
        DebateProtocol(FakeLLM(), voices={"judge": FakeLLM()})


async def test_when_everyone_agrees_the_critic_must_argue_the_best_alternative():
    llm = FakeLLM(Argument=argue(**AGREE), Challenge=challenge, Rebuttal=rebut(**AGREE))
    transcript = await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    first, *answers = transcript.rounds[1]
    assert (first.agent_type, first.position, first.stance) == ("critic", "Wait", "challenge")
    assert [(a.agent_type, a.stance) for a in answers] == [("reasoning", "own"), ("risk", "own")]


async def test_the_others_have_to_answer_the_challenge():
    llm = FakeLLM(Argument=argue(**AGREE), Challenge=challenge, Rebuttal=rebut(**AGREE))
    await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    answers = llm.prompts("Rebuttal")
    assert len(answers) == 2
    assert all("Waiting a quarter costs little" in prompt for prompt in answers)


async def test_arguing_the_other_side_does_not_change_the_critics_own_position():
    llm = FakeLLM(Argument=argue(**AGREE), Challenge=challenge, Rebuttal=rebut(**AGREE))
    transcript = await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert transcript.final_positions["critic"] == "Launch"


async def test_the_challenge_cannot_be_for_the_option_everyone_already_chose():
    from pydantic import ValidationError

    from app.consensus.debate_protocol import challenge_schema

    with pytest.raises(ValidationError):
        challenge_schema(OPTIONS, agreed="Launch").model_validate(
            {"position": "Launch", "argument": "x"}
        )


async def test_a_split_first_round_gets_no_challenge():
    llm = FakeLLM(
        Argument=argue(reasoning="Launch", risk="Wait", critic="Wait"),
        Challenge=challenge,
        Rebuttal=rebut(reasoning="Launch", risk="Wait", critic="Wait"),
    )
    await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert llm.prompts("Challenge") == []


async def test_if_the_challenge_fails_everyone_rebuts_as_usual():
    llm = FakeLLM(Argument=argue(**AGREE), Challenge=broken, Rebuttal=rebut(**AGREE))
    transcript = await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert [a.agent_type for a in transcript.rounds[1]] == ["reasoning", "risk", "critic"]


async def test_every_debater_argues_in_every_round():
    llm = FakeLLM(
        Argument=argue(reasoning="Launch", risk="Wait", critic="Wait"),
        Rebuttal=rebut(reasoning="Wait", risk="Wait", critic="Wait"),
    )
    transcript = await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert [[a.agent_type for a in r] for r in transcript.rounds] == [
        ["reasoning", "risk", "critic"]
    ] * 2
    assert transcript.final_positions == {"reasoning": "Wait", "risk": "Wait", "critic": "Wait"}
    assert transcript.tokens == 60


async def test_rebuttals_see_the_opposing_arguments():
    llm = FakeLLM(
        Argument=argue(reasoning="Launch", risk="Wait", critic="Wait"),
        Rebuttal=rebut(reasoning="Launch", risk="Wait", critic="Wait"),
    )
    await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    reasoning_prompt = llm.prompts("Rebuttal")[0]
    assert "risk says so" in reasoning_prompt
    assert "Demand is up." in reasoning_prompt


async def test_a_rebuttal_without_acknowledgment_is_rejected():
    from pydantic import ValidationError

    from app.consensus.debate_protocol import rebuttal_schema

    with pytest.raises(ValidationError):
        rebuttal_schema(OPTIONS).model_validate(
            {"position": "Wait", "argument": "no", "acknowledged_opposing_point": ""}
        )


async def test_a_position_outside_the_options_is_rejected():
    from pydantic import ValidationError

    from app.consensus.debate_protocol import argument_schema

    with pytest.raises(ValidationError):
        argument_schema(OPTIONS).model_validate({"position": "Do both", "argument": "why not"})


async def test_an_agent_that_fails_a_round_keeps_its_last_position():
    llm = FakeLLM(Argument=argue(reasoning="Launch", risk="Wait", critic="Wait"), Rebuttal=broken)
    transcript = await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert transcript.rounds[1] == []
    assert transcript.final_positions["reasoning"] == "Launch"
