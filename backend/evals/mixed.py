"""Run the debate again with a different model for each debater, on the saved findings.

    cd backend && .venv/bin/python -m evals.mixed

Run evals.run and evals.rejudge first. Only the debate and vote change: the options and the
findings are the saved ones, and the write-up is by the same synthesizer as in evals.rejudge.
"""

import asyncio
import json
import time
from datetime import date

from app.agents.base import AgentResult
from app.agents.synthesizer_agent import SynthesizerAgent
from app.consensus.debate_protocol import DebateArgument
from app.consensus.engine import ConsensusEngine
from app.llm import LLM, get_llm, make_llm
from evals.judge import judge_pair
from evals.report import debate_facts, sign_test, summarize
from evals.run import HERE, JUDGE_MODEL, RESULTS

# reasoning keeps the default model
VOICES = {"risk": "anthropic:claude-opus-5-5", "critic": "deepseek:deepseek-flash"}


async def debate(
    engine: ConsensusEngine, writer: SynthesizerAgent, saved: dict, problem: str | None = None
) -> dict:
    """Debate, vote and write up again, from a saved run's options and findings."""
    started = time.perf_counter()
    ours, problem = saved["pipeline"], problem or saved["question"]
    evidence = [
        AgentResult(task_id="", confidence=0, agent_type=f["agent_type"], output=f["output"])
        for f in ours["findings"]
    ]
    outcome = await engine.run(problem, ours["options"], evidence)
    speeches = [a.model_dump() for round_ in outcome.transcript.rounds for a in round_]
    text = "\n".join(DebateArgument(**a).as_line() for a in speeches)
    written = await writer.write(problem, outcome.tally.winner, evidence, text)
    return {
        "winner": outcome.tally.winner,
        "resolution": outcome.resolution.value,
        "confidence": outcome.tally.confidence,
        "ballots": [b.model_dump() for b in outcome.ballots],
        "debate": speeches,
        "private_evidence": outcome.transcript.private_evidence,
        "decision": written.value.decision,
        "tokens": outcome.tokens + written.tokens,
        "seconds": round(time.perf_counter() - started),
    }


async def one(path, engine, writer, judge: LLM, limit: asyncio.Semaphore) -> dict | None:
    saved = json.loads(path.read_text())
    problem, background = saved["question"], saved["background"]
    async with limit:
        try:
            if "mixed" not in saved:
                saved["mixed"] = await debate(engine, writer, saved)
                path.write_text(json.dumps(saved, indent=1, default=str))
            if "mixed_judgments" not in saved:
                text = saved["mixed"]["decision"]
                rivals = {
                    "vs_solo": saved["solo"]["decision"],
                    "vs_same_evidence": saved["same_evidence"]["decision"],
                    "vs_one_model_debate": saved["rewrite"]["decision"],
                }
                verdicts = await asyncio.gather(
                    *(judge_pair(judge, problem, background, text, r) for r in rivals.values())
                )
                saved["mixed_judgments"] = dict(zip(rivals, verdicts, strict=True))
                path.write_text(json.dumps(saved, indent=1, default=str))
        except Exception as exc:  # one bad question must not stop the others
            print(f"{path.stem} FAILED {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            return None
    print(path.stem, saved["mixed_judgments"]["vs_one_model_debate"]["result"], flush=True)
    return saved


def report(results: list[dict]) -> tuple[dict, str]:
    as_pipeline = [
        {**r, "pipeline": {**r["pipeline"], **r["mixed"]}, "judgments": r["mixed_judgments"]}
        for r in results
    ]
    summary = summarize(as_pipeline)
    head = [r["mixed_judgments"]["vs_one_model_debate"]["result"] for r in results]
    wins, losses = head.count("ours"), head.count("theirs")
    before = [debate_facts(r["pipeline"]["debate"]) for r in results]
    summary["vs_one_model_debate"] = {
        "ours": wins,
        "theirs": losses,
        "tie": head.count("tie"),
        "p_value": sign_test(wins, losses),
    }
    summary["one_model"] = {
        "unanimous_round_1": sum(f["unanimous_round_1"] for f in before),
        "position_changes": sum(f["position_changes"] for f in before),
    }
    summary["different_winner_from_one_model_debate"] = sum(
        r["mixed"]["winner"] != r["pipeline"]["winner"] for r in results
    )
    summary["escalated"] = sum(r["mixed"]["resolution"] == "escalated" for r in results)
    n = summary["questions"]

    def row(name: str, key: str) -> str:
        t = summary[key]
        return f"| {name} | {t['ours']} | {t['theirs']} | {t['tie']} | {t['p_value']} |"

    text = f"""# A different model for each debater

Run on {date.today().isoformat()}. {n} questions, judged blind by `{JUDGE_MODEL}` in both orders.

Debaters: reasoning on the default model, risk on `{VOICES["risk"]}`, critic on
`{VOICES["critic"]}`. The options, the findings and the synthesizer are the same as in the
one-model debate, so only the debate and the vote differ.

| | One model | Mixed models |
| --- | --- | --- |
| Debates where everyone agreed in round 1 | {summary["one_model"]["unanimous_round_1"]} of {n} | {summary["unanimous_round_1"]} of {n} |
| Times a debater changed position | {summary["one_model"]["position_changes"]} | {summary["position_changes"]} |

- The mixed debate chose a different option from the one-model debate in {summary["different_winner_from_one_model_debate"]} of {n} questions.
- {summary["escalated"]} of {n} mixed debates ended too close to call.
- Mean tokens for the debate, vote and write-up: {summary["mean_tokens"]["pipeline"]:,}.

| Mixed debate compared with | Wins | Loses | Tie | p-value |
| --- | --- | --- | --- | --- |
{row("The one-model debate", "vs_one_model_debate")}
{row("One agent with the same findings", "vs_same_evidence")}
{row("One agent with one web search", "vs_solo")}

Limits: one run per question, one judge model, no ground truth. The three models differ in
strength as well as in kind, so this cannot separate "different" from "stronger".
"""
    return summary, text


async def main() -> None:
    llm = get_llm()
    voices = {agent: make_llm(*spec.split(":", 1)) for agent, spec in VOICES.items()}
    engine, writer = ConsensusEngine(llm, voices=voices), SynthesizerAgent(llm)
    judge = make_llm("anthropic", JUDGE_MODEL)
    limit = asyncio.Semaphore(6)
    done = await asyncio.gather(
        *(one(p, engine, writer, judge, limit) for p in sorted(RESULTS.glob("q*.json")))
    )
    summary, text = report([r for r in done if r])
    (RESULTS / "summary_mixed.json").write_text(json.dumps(summary, indent=1))
    (HERE / "RESULTS-mixed.md").write_text(text)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
