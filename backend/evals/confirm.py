"""Confirm the private-evidence debate on a second, fresh set of questions.

    cd backend && .venv/bin/python -m evals.confirm

The comparison that counts was fixed before this was run: the debate in which each debater
brings its own evidence, against one agent that is given all of the same evidence.
"""

import asyncio
import json
import time
from datetime import date

from langgraph.checkpoint.memory import InMemorySaver

from app.agents.synthesizer_agent import SynthesizerAgent
from app.consensus.engine import ConsensusEngine
from app.llm import get_llm, make_llm
from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from app.tools.web_search import get_web_search
from evals.arms import same_evidence
from evals.judge import judge_pair
from evals.mixed import debate
from evals.questions import CONFIRMATION
from evals.report import debate_facts, sign_test
from evals.run import HERE, JUDGE_MODEL, RESULTS
from evals.throttle import Throttled

OUT = HERE / "results_confirmation"
# The single agent's usual brief is shorter than the synthesizer's. This control gives it the
# synthesizer's own writing instructions, so the only difference left is the debate.
WRITE_LIKE_THE_SYNTHESIZER = SynthesizerAgent.system_prompt.split("Do not change the winner.")[1]
CONTROL_PAIRS = [
    ("private_vs_control", "private", "control"),
    ("plain_vs_control", "plain", "control"),
]
PRIMARY = "private_vs_all_evidence"
PAIRS = [
    (PRIMARY, "private", "all_evidence"),
    ("private_vs_plain", "private", "plain"),
    ("private_vs_same_evidence", "private", "same_evidence"),
    ("plain_vs_same_evidence", "plain", "same_evidence"),
]


async def research(graph, key: str, problem: str, background: str) -> dict:
    """The planning and analysis stage only: options and findings, with no debate."""
    started = time.perf_counter()
    state = await graph.ainvoke(
        initial_state(key, problem, {"background": background}, debate=False),
        {"configurable": {"thread_id": f"{key}-{time.time()}"}},
    )
    results = state["agent_results"]
    return {
        "options": state["options"],
        "findings": [
            {"agent_type": r["agent_type"], "output": r["output"]}
            for r in results
            if not r.get("error")
        ],
        "tasks": len(results),
        "task_errors": [
            f"{r['agent_type']}: {r['error'][:200]}" for r in results if r.get("error")
        ],
        "tokens": state["tokens_used"],
        "seconds": round(time.perf_counter() - started),
    }


async def one(number: int, graph, plain, private, writer, llm, judge, limit: asyncio.Semaphore):
    problem, background = CONFIRMATION[number]
    path = OUT / f"c{number + 1:02d}.json"
    saved: dict = json.loads(path.read_text()) if path.exists() else {}
    saved.update(question=problem, background=background)
    brief = f"{problem}\nBackground: {background}"

    def save() -> None:
        path.write_text(json.dumps(saved, indent=1, default=str))

    async with limit:
        try:
            if "pipeline" not in saved:
                saved["pipeline"] = await research(graph, path.stem, problem, background)
                save()
            found = saved["pipeline"]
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
                saved["same_evidence"], saved["all_evidence"] = await asyncio.gather(
                    same_evidence(llm, problem, background, found["options"], found["findings"]),
                    same_evidence(
                        llm, problem, background, found["options"], found["findings"] + extra
                    ),
                )
                save()
            if "judgments" not in saved:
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
                saved["judgments"] = dict(zip([n for n, _, _ in PAIRS], verdicts, strict=True))
                save()
            if "control" not in saved:
                extra = [
                    {"agent_type": f"extra web search ({agent})", "output": text}
                    for agent, text in saved["private"]["private_evidence"].items()
                ]
                saved["control"] = await same_evidence(
                    llm,
                    problem,
                    background,
                    found["options"],
                    found["findings"] + extra,
                    brief=WRITE_LIKE_THE_SYNTHESIZER.strip(),
                )
                save()
            if "private_vs_control" not in saved["judgments"]:
                verdicts = await asyncio.gather(
                    *(
                        judge_pair(
                            judge,
                            problem,
                            background,
                            saved[ours]["decision"],
                            saved[theirs]["decision"],
                        )
                        for _, ours, theirs in CONTROL_PAIRS
                    )
                )
                saved["judgments"].update(
                    dict(zip([n for n, _, _ in CONTROL_PAIRS], verdicts, strict=True))
                )
                save()
        except Exception as exc:  # one bad question must not stop the others
            print(f"{path.stem} FAILED {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            return None
    print(path.stem, "private vs all evidence:", saved["judgments"][PRIMARY]["result"], flush=True)
    return saved


def tally(outcomes: list[str]) -> dict:
    wins, losses = outcomes.count("ours"), outcomes.count("theirs")
    return {
        "ours": wins,
        "theirs": losses,
        "tie": outcomes.count("tie"),
        "p_value": sign_test(wins, losses),
    }


def report(results: list[dict], first: list[str]) -> tuple[dict, str]:
    """first: the primary comparison's outcomes on the first question set."""
    n = len(results)
    summary: dict = {"questions": n}
    for name, _, _ in PAIRS + CONTROL_PAIRS:
        summary[name] = tally([r["judgments"][name]["result"] for r in results])
    for arm in ("plain", "private"):
        facts = [debate_facts(r[arm]["debate"]) for r in results]
        summary[arm] = {
            "unanimous_round_1": sum(f["unanimous_round_1"] for f in facts),
            "position_changes": sum(f["position_changes"] for f in facts),
            "mean_tokens": round(sum(r[arm]["tokens"] for r in results) / n),
        }
    summary["different_winner"] = sum(
        r["private"]["winner"] != r["plain"]["winner"] for r in results
    )
    summary["tasks"] = sum(r["pipeline"]["tasks"] for r in results)
    summary["failed_tasks"] = sum(len(r["pipeline"]["task_errors"]) for r in results)
    summary["first_set"] = tally(first)
    summary["both_sets"] = tally(first + [r["judgments"][PRIMARY]["result"] for r in results])

    def row(label: str, t: dict) -> str:
        return f"| {label} | {t['ours']} | {t['theirs']} | {t['tie']} | {t['p_value']} |"

    plain, private = summary["plain"], summary["private"]
    text = f"""# Confirmation: the private-evidence debate on fresh questions

Run on {date.today().isoformat()}. {n} new questions with new research, judged blind by
`{JUDGE_MODEL}` in both orders. The first set suggested that a debate in which each debater
brings its own evidence beats one agent given all of the same evidence. That comparison was
fixed as the test before this run.

| The private-evidence debate against one agent with all the same evidence | Debate wins | Agent wins | Tie | p-value |
| --- | --- | --- | --- | --- |
{row("First set (24 questions, where the idea came from)", summary["first_set"])}
{row(f"This set ({n} fresh questions)", summary[PRIMARY])}
{row("Both sets together", summary["both_sets"])}

A p-value above 0.05 means the difference could be chance. Read the control below before
drawing a conclusion from this table: it changes what the lead means.

Other comparisons on this set:

| Comparison | First wins | Second wins | Tie | p-value |
| --- | --- | --- | --- | --- |
{row("Private-evidence debate against plain debate", summary["private_vs_plain"])}
{row("Private-evidence debate against one agent with the findings only", summary["private_vs_same_evidence"])}
{row("Plain debate against one agent with the findings only", summary["plain_vs_same_evidence"])}

Control. In the rows above the single agent wrote from a shorter brief than the debate's final
write-up. Here it has all the evidence and the same writing instructions as that write-up, so
the debate is the only difference left:

| Comparison | Debate wins | Agent wins | Tie | p-value |
| --- | --- | --- | --- | --- |
{row("Private-evidence debate against the control agent", summary["private_vs_control"])}
{row("Plain debate against the control agent", summary["plain_vs_control"])}

If the control rows are close to even, the lead in the first table came from the writing
instructions and not from the debate.

| | Plain debate | Private-evidence debate |
| --- | --- | --- |
| Everyone agreed in round 1 | {plain["unanimous_round_1"]} of {n} | {private["unanimous_round_1"]} of {n} |
| Times a debater changed position | {plain["position_changes"]} | {private["position_changes"]} |
| Mean tokens (debate, vote, write-up) | {plain["mean_tokens"]:,} | {private["mean_tokens"]:,} |

- The two debates chose a different option in {summary["different_winner"]} of {n} questions.
- {summary["failed_tasks"]} of {summary["tasks"]} analysis tasks failed in the research for this set.

Limits: one run per question, one judge model, no ground truth.
"""
    return summary, text


async def main() -> None:
    OUT.mkdir(exist_ok=True)
    gate = asyncio.Semaphore(10)  # the account refuses more than about a dozen requests at once
    llm = Throttled(get_llm(), gate)
    judge = Throttled(make_llm("anthropic", JUDGE_MODEL), gate)
    search = get_web_search()
    graph = build_graph(llm, search).compile(checkpointer=InMemorySaver())
    writer = SynthesizerAgent(llm)
    plain, private = ConsensusEngine(llm), ConsensusEngine(llm, research=search)
    limit = asyncio.Semaphore(6)
    done = await asyncio.gather(
        *(
            one(n, graph, plain, private, writer, llm, judge, limit)
            for n in range(len(CONFIRMATION))
        )
    )
    first = [
        json.loads(p.read_text())["private_judgments"][PRIMARY]["result"]
        for p in sorted(RESULTS.glob("q*.json"))
    ]
    summary, text = report([r for r in done if r], first)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    (HERE / "RESULTS-confirmation.md").write_text(text)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
