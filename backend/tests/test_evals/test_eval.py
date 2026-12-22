import pytest
from pydantic import ValidationError

from evals.arms import pick_schema, same_evidence, solo
from evals.judge import combine, judge_pair
from evals.report import debate_facts, sign_test, summarize
from tests.fakes import FakeLLM, fake_search

FINDINGS = [{"agent_type": "research", "output": "Rivals launch in May."}]


async def test_the_solo_agent_answers_from_one_web_search():
    llm = FakeLLM(SoloAnswer=lambda s, u: {"recommendation": "Launch", "decision": "Because."})
    answer = await solo(llm, fake_search, "Launch now?", "Small team")
    assert "Demand is up 12%." in llm.prompts("SoloAnswer")[0]
    assert "Small team" in llm.prompts("SoloAnswer")[0]
    assert (answer["recommendation"], answer["decision"], answer["tokens"]) == (
        "Launch",
        "Because.",
        10,
    )


async def test_the_same_evidence_agent_sees_the_findings_and_picks_one_option():
    llm = FakeLLM(Pick=lambda s, u: {"choice": "Wait", "decision": "Because."})
    answer = await same_evidence(llm, "Launch now?", "", ["Launch", "Wait"], FINDINGS)
    assert "Rivals launch in May." in llm.prompts("Pick")[0]
    assert answer["choice"] == "Wait"


def test_a_pick_must_be_one_of_the_options():
    with pytest.raises(ValidationError):
        pick_schema(["Launch", "Wait"]).model_validate({"choice": "Both", "decision": "x"})


@pytest.mark.parametrize(
    ("ours_shown_first", "ours_shown_second", "result"),
    [
        ("A", "B", "ours"),
        ("B", "A", "theirs"),
        ("tie", "tie", "tie"),
        ("A", "A", "tie"),  # the judge just prefers whatever is shown first
        ("A", "tie", "tie"),
    ],
)
def test_a_win_counts_only_if_it_holds_in_both_orders(ours_shown_first, ours_shown_second, result):
    assert combine(ours_shown_first, ours_shown_second) == result


async def test_a_judge_that_always_prefers_the_first_answer_produces_a_tie():
    llm = FakeLLM(Verdict=lambda s, u: {"reasoning": "r", "better": "A"})
    verdict = await judge_pair(llm, "Launch now?", "", ours="OURS TEXT", theirs="THEIR TEXT")
    first, second = llm.prompts("Verdict")
    assert first.index("OURS TEXT") < first.index("THEIR TEXT")
    assert second.index("THEIR TEXT") < second.index("OURS TEXT")
    assert verdict["result"] == "tie"


async def test_a_judge_that_follows_the_content_produces_a_win():
    def prefers_ours(system, user):
        ours_is_a = user.index("OURS TEXT") < user.index("THEIR TEXT")
        return {"reasoning": "r", "better": "A" if ours_is_a else "B"}

    verdict = await judge_pair(FakeLLM(Verdict=prefers_ours), "Q?", "", "OURS TEXT", "THEIR TEXT")
    assert verdict["result"] == "ours"


def test_the_judge_is_not_told_which_answer_came_from_the_debate():
    from evals.judge import RUBRIC

    assert "debate" not in RUBRIC.lower() and "agent" not in RUBRIC.lower()


def speech(agent, round_, position, stance="own"):
    return {"agent_type": agent, "round": round_, "position": position, "stance": stance}


def test_debate_facts_ignore_the_assigned_challenge():
    debate = [
        speech("reasoning", 1, "Launch"),
        speech("risk", 1, "Launch"),
        speech("critic", 1, "Launch"),
        speech("critic", 2, "Wait", "challenge"),
        speech("reasoning", 2, "Launch"),
        speech("risk", 2, "Wait"),
    ]
    assert debate_facts(debate) == {"unanimous_round_1": True, "position_changes": 1}


class Busy:
    """An LLM that records how many calls run at once, and can fail with a rate limit first."""

    def __init__(self, failures: int = 0):
        self.now = self.most = self.calls = 0
        self.failures = failures

    async def structured(self, schema, system, user):
        import asyncio

        self.calls += 1
        if self.calls <= self.failures:
            raise type("RateLimitError", (Exception,), {})("429")
        self.now += 1
        self.most = max(self.most, self.now)
        await asyncio.sleep(0)
        self.now -= 1
        return "reply"


async def test_requests_are_held_to_a_limit():
    import asyncio

    from evals.throttle import Throttled

    busy = Busy()
    llm = Throttled(busy, asyncio.Semaphore(2))
    await asyncio.gather(*(llm.structured(None, "s", "u") for _ in range(7)))
    assert busy.most == 2


async def test_a_rate_limit_is_retried_and_other_errors_are_not():
    import asyncio

    from evals.throttle import Throttled

    busy = Busy(failures=2)
    assert await Throttled(busy, asyncio.Semaphore(2), wait=0).structured(None, "s", "u") == "reply"

    class Broken:
        async def structured(self, schema, system, user):
            raise ValueError("bad")

    with pytest.raises(ValueError):
        await Throttled(Broken(), asyncio.Semaphore(2), wait=0).structured(None, "s", "u")


def test_sign_test():
    assert sign_test(0, 0) == 1.0
    assert sign_test(5, 0) == pytest.approx(0.0625)
    assert sign_test(3, 3) == 1.0


def result(vs_solo, vs_same, choice):
    return {
        "pipeline": {"winner": "Launch", "tokens": 100, "seconds": 50, "debate": []},
        "solo": {"tokens": 10, "seconds": 5},
        "same_evidence": {"choice": choice, "tokens": 20, "seconds": 5},
        "judgments": {"vs_solo": {"result": vs_solo}, "vs_same_evidence": {"result": vs_same}},
    }


def test_summary_counts_wins_and_agreement():
    summary = summarize(
        [
            result("ours", "tie", "Launch"),
            result("theirs", "tie", "Wait"),
            result("ours", "ours", "Launch"),
        ]
    )
    assert summary["questions"] == 3
    assert summary["vs_solo"] == {"ours": 2, "theirs": 1, "tie": 0, "p_value": 1.0}
    assert summary["vs_same_evidence"]["tie"] == 2
    assert summary["same_choice_as_debate"] == 2
    assert summary["mean_tokens"] == {"pipeline": 100, "solo": 10, "same_evidence": 20}
