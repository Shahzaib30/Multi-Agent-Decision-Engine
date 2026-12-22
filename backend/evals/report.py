"""Turn per-question results into counts and a Markdown report."""

from math import comb
from statistics import mean

ARMS = ("pipeline", "solo", "same_evidence")


def sign_test(wins: int, losses: int) -> float:
    """Two-sided p-value for 'wins and losses are equally likely'. Ties are left out."""
    n = wins + losses
    if n == 0:
        return 1.0
    tail = sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n
    return round(min(1.0, 2 * tail), 4)


def debate_facts(debate: list[dict]) -> dict:
    """Assigned challenge speeches are not the speaker's own position, so they are left out."""
    own = [a for a in debate if a.get("stance", "own") == "own"]
    changes = 0
    last: dict[str, str] = {}
    for speech in sorted(own, key=lambda a: a["round"]):
        agent, position = speech["agent_type"], speech["position"]
        changes += agent in last and last[agent] != position
        last[agent] = position
    return {
        "unanimous_round_1": len({a["position"] for a in own if a["round"] == 1}) == 1,
        "position_changes": changes,
    }


def _tally(results: list[dict], pair: str) -> dict:
    outcomes = [r["judgments"][pair]["result"] for r in results]
    counts = {k: outcomes.count(k) for k in ("ours", "theirs", "tie")}
    return {**counts, "p_value": sign_test(counts["ours"], counts["theirs"])}


def summarize(results: list[dict]) -> dict:
    facts = [debate_facts(r["pipeline"]["debate"]) for r in results]
    return {
        "questions": len(results),
        "vs_solo": _tally(results, "vs_solo"),
        "vs_same_evidence": _tally(results, "vs_same_evidence"),
        "same_choice_as_debate": sum(
            r["same_evidence"]["choice"] == r["pipeline"]["winner"] for r in results
        ),
        "unanimous_round_1": sum(f["unanimous_round_1"] for f in facts),
        "position_changes": sum(f["position_changes"] for f in facts),
        "mean_tokens": {arm: round(mean(r[arm]["tokens"] for r in results)) for arm in ARMS},
        "mean_seconds": {arm: round(mean(r[arm]["seconds"] for r in results)) for arm in ARMS},
    }


def markdown(summary: dict, model: str, judge: str, day: str) -> str:
    def row(name: str, t: dict) -> str:
        return f"| {name} | {t['ours']} | {t['theirs']} | {t['tie']} | {t['p_value']} |"

    n, tokens, seconds = summary["questions"], summary["mean_tokens"], summary["mean_seconds"]
    return f"""# Debate against a single agent

Run on {day}. {n} questions. Answers by `{model}`, judged blind by `{judge}`.

Each pair of answers was judged twice with the positions swapped. A win counts only when the
judge preferred the same answer both times. The p-value is a two-sided sign test on wins and
losses; a value above 0.05 means the difference could be chance.

| Full debate compared with | Debate wins | Debate loses | Tie | p-value |
| --- | --- | --- | --- | --- |
{row("One agent with one web search", summary["vs_solo"])}
{row("One agent with the debate's own findings", summary["vs_same_evidence"])}

- The single agent given the same findings chose the same option as the debate in {summary["same_choice_as_debate"]} of {n} questions.
- All debaters agreed in round 1 in {summary["unanimous_round_1"]} of {n} debates.
- Debaters changed position {summary["position_changes"]} times in total.

| | Full debate | One agent, one search | One agent, same findings |
| --- | --- | --- | --- |
| Mean tokens | {tokens["pipeline"]:,} | {tokens["solo"]:,} | {tokens["same_evidence"]:,} (plus the research) |
| Mean seconds | {seconds["pipeline"]} | {seconds["solo"]} | {seconds["same_evidence"]} (plus the research) |

Limits: one run per question, one judge model, and no ground truth. The judge rates the written
recommendation, not what happened after someone followed it.
"""
