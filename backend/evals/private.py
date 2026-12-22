"""Does a debate work better when each debater brings its own evidence?

    cd backend && .venv/bin/python -m evals.private

Run evals.run and evals.rejudge first. From each saved run's options and findings, this makes:

  plain         the debate as it is, now that debaters are told the background
  private       the same, but each debater first runs one web search from its own angle
  all_evidence  one agent, no debate, given the findings and all three of those searches

The last one is the fair test: it has everything the private debate has, except the debate.
"""

import asyncio
import json
import sys
from datetime import date

from app.agents.synthesizer_agent import SynthesizerAgent
from app.consensus.engine import ConsensusEngine
from app.llm import LLM, get_llm, make_llm
from app.tools.web_search import get_web_search
from evals.arms import same_evidence
from evals.judge import judge_pair
from evals.mixed import debate
from evals.report import debate_facts, sign_test
from evals.run import HERE, JUDGE_MODEL, RESULTS

# (name, ours, theirs): each is an arm made here or an answer saved by an earlier script
PAIRS = [
    ("private_vs_plain", "private", "plain"),
    ("private_vs_all_evidence", "private", "all_evidence"),
    ("private_vs_same_evidence", "private", "same_evidence"),
    ("plain_vs_same_evidence", "plain", "same_evidence"),
    ("plain_vs_before_background", "plain", "rewrite"),
]


async def one(path, plain, private, writer, llm, judge: LLM, limit: asyncio.Semaphore):
    saved = json.loads(path.read_text())
    problem, background = saved["question"], saved["background"]
    brief = f"{problem}\nBackground: {background}"

    def save() -> None:
        path.write_text(json.dumps(saved, indent=1, default=str))

    async with limit:
        try:
            if "plain" not in saved or "private" not in saved:
                saved["plain"], saved["private"] = await asyncio.gather(
                    debate(plain, writer, saved, brief), debate(private, writer, saved, brief)
                )
                save()
            if "all_evidence" not in saved:
                extra = [
                    {"agent_type": f"extra web search ({agent})", "output": text}
                    for agent, text in saved["private"]["private_evidence"].items()
                ]
                saved["all_evidence"] = await same_evidence(
                    llm,
                    problem,
                    background,
                    saved["pipeline"]["options"],
                    saved["pipeline"]["findings"] + extra,
                )
                save()
            if "private_judgments" not in saved:
                verdicts = await asyncio.gather(
                    *(
                        judge_pair(
                            judge,
                            problem,
                            background,
                            saved[ours]["decision"],
                            saved[theirs]["decision"],
                        )
                        for _, ours, theirs in PAIRS
                    )
                )
                names = [name for name, _, _ in PAIRS]
                saved["private_judgments"] = dict(zip(names, verdicts, strict=True))
                save()
        except Exception as exc:  # one bad question must not stop the others
            print(f"{path.stem} FAILED {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            return None
    judged = saved["private_judgments"]
    print(
        path.stem,
        "vs plain:",
        judged["private_vs_plain"]["result"],
        "| vs all evidence:",
        judged["private_vs_all_evidence"]["result"],
        flush=True,
    )
    return saved


def report(results: list[dict]) -> tuple[dict, str]:
    n = len(results)
    summary: dict = {"questions": n}
    for name, _, _ in PAIRS:
        outcomes = [r["private_judgments"][name]["result"] for r in results]
        wins, losses = outcomes.count("ours"), outcomes.count("theirs")
        summary[name] = {
            "ours": wins,
            "theirs": losses,
            "tie": outcomes.count("tie"),
            "p_value": sign_test(wins, losses),
        }
    for arm in ("plain", "private"):
        facts = [debate_facts(r[arm]["debate"]) for r in results]
        summary[arm] = {
            "unanimous_round_1": sum(f["unanimous_round_1"] for f in facts),
            "position_changes": sum(f["position_changes"] for f in facts),
            "escalated": sum(r[arm]["resolution"] == "escalated" for r in results),
            "mean_tokens": round(sum(r[arm]["tokens"] for r in results) / n),
            "mean_seconds": round(sum(r[arm]["seconds"] for r in results) / n),
        }
    summary["different_winner"] = sum(
        r["private"]["winner"] != r["plain"]["winner"] for r in results
    )
    summary["all_evidence_same_choice_as_private"] = sum(
        r["all_evidence"]["choice"] == r["private"]["winner"] for r in results
    )
    summary["searches_that_found_something"] = sum(
        len(r["private"]["private_evidence"]) for r in results
    )

    def row(label: str, key: str) -> str:
        t = summary[key]
        return f"| {label} | {t['ours']} | {t['theirs']} | {t['tie']} | {t['p_value']} |"

    plain, private = summary["plain"], summary["private"]
    text = f"""# A debate where each debater brings its own evidence

Run on {date.today().isoformat()}. {n} questions, judged blind by `{JUDGE_MODEL}` in both orders.

Before the debate, each debater ran one web search from its own angle: evidence and results
(reasoning), failures and risks (risk), criticism (critic). Only that debater saw the results.
The options and findings are the saved ones from the first run. Both debates here were told the
background, which earlier debates were not.

| | Plain debate | Debate with private evidence |
| --- | --- | --- |
| Everyone agreed in round 1 | {plain["unanimous_round_1"]} of {n} | {private["unanimous_round_1"]} of {n} |
| Times a debater changed position | {plain["position_changes"]} | {private["position_changes"]} |
| Too close to call | {plain["escalated"]} | {private["escalated"]} |
| Mean tokens (debate, vote, write-up) | {plain["mean_tokens"]:,} | {private["mean_tokens"]:,} |
| Mean seconds | {plain["mean_seconds"]} | {private["mean_seconds"]} |

- The two debates chose a different option in {summary["different_winner"]} of {n} questions.
- {summary["searches_that_found_something"]} of {3 * n} private searches returned results.
- One agent given all the same evidence chose the same option as the private debate in {summary["all_evidence_same_choice_as_private"]} of {n}.

| Comparison | First wins | Second wins | Tie | p-value |
| --- | --- | --- | --- | --- |
{row("Private debate against plain debate", "private_vs_plain")}
{row("Private debate against one agent with all the same evidence", "private_vs_all_evidence")}
{row("Private debate against one agent with the original findings", "private_vs_same_evidence")}
{row("Plain debate against one agent with the original findings", "plain_vs_same_evidence")}
{row("Plain debate with background against the earlier one without", "plain_vs_before_background")}

The second row is the fair test of the debate itself, because both sides have the same evidence.
A p-value above 0.05 means the difference could be chance.

Limits: one run per question, one judge model, no ground truth. The saved findings come from
runs in which some analysis tasks were declined by a safety filter, a fault fixed since.
"""
    return summary, text


async def main() -> None:
    llm, search = get_llm(), get_web_search()
    writer = SynthesizerAgent(llm)
    plain, private = ConsensusEngine(llm), ConsensusEngine(llm, research=search)
    judge = make_llm("anthropic", JUDGE_MODEL)
    # Each question runs two debates at once. More than 3 questions hits the API's concurrency limit
    limit = asyncio.Semaphore(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    done = await asyncio.gather(
        *(
            one(p, plain, private, writer, llm, judge, limit)
            for p in sorted(RESULTS.glob("q*.json"))
        )
    )
    summary, text = report([r for r in done if r])
    (RESULTS / "summary_private.json").write_text(json.dumps(summary, indent=1))
    (HERE / "RESULTS-private.md").write_text(text)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
