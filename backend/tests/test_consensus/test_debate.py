"""Debate protocol: positions, forced acknowledgment, dropouts."""

import pytest

from app.agents.base import AgentResult
from app.consensus.debate_protocol import DebateProtocol
from tests.fakes import FakeLLM, broken, speaker

OPTIONS = ["Launch", "Wait"]
EVIDENCE = [AgentResult(agent_type="research", task_id="t1", output="Demand is up.", confidence=0.9)]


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


async def test_every_debater_argues_in_every_round():
    llm = FakeLLM(
        Argument=argue(reasoning="Launch", risk="Wait", critic="Wait"),
        Rebuttal=rebut(reasoning="Wait", risk="Wait", critic="Wait"),
    )
    transcript = await DebateProtocol(llm).run("Launch now?", OPTIONS, EVIDENCE)
    assert [[a.agent_type for a in r] for r in transcript.rounds] == [["reasoning", "risk", "critic"]] * 2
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
