"""Compare the full debate with a single agent, on real models.

    cd backend && .venv/bin/python -m evals.run            # every question
    cd backend && .venv/bin/python -m evals.run --limit 2  # the first two

Each question costs roughly $0.60. Finished steps are saved in evals/results/, so a run that
stops can be started again without paying twice.
"""

import argparse
import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path

from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver

from app.config import get_settings
from app.llm import LLM, get_llm
from app.orchestration.graph.state import initial_state
from app.orchestration.master_orchestrator import build_graph
from app.tools.web_search import get_web_search
from evals.arms import same_evidence, solo
from evals.judge import judge_pair
from evals.questions import QUESTIONS
from evals.report import markdown, summarize

HERE = Path(__file__).parent
RESULTS = HERE / "results"
JUDGE_MODEL = "claude-opus-5-5"


async def pipeline(graph, key: str, problem: str, background: str) -> dict:
    started = time.perf_counter()
    state = await graph.ainvoke(
        initial_state(key, problem, {"background": background}),
        {"configurable": {"thread_id": f"{key}-{time.time()}"}},
    )
    return {
        "options": state["options"],
        "winner": state["vote_tally"]["winner"],
        "resolution": state["vote_tally"]["resolution"],
        "confidence": state["confidence_score"],
        "risk": state["risk_score"],
        "decision": state["final_decision"],
        "debate": state["debate_transcript"],
        "findings": [
            {"agent_type": r["agent_type"], "output": r["output"]}
            for r in state["agent_results"]
            if not r.get("error")
        ],
        "failed_tasks": sum(bool(r.get("error")) for r in state["agent_results"]),
        "task_errors": [
            f"{r['agent_type']}: {r['error'][:300]}"
            for r in state["agent_results"]
            if r.get("error")
        ],
        "tokens": state["tokens_used"],
        "seconds": round(time.perf_counter() - started),
    }


async def evaluate(number: int, graph, llm: LLM, judge: LLM, search, limit: asyncio.Semaphore):
    problem, background = QUESTIONS[number]
    path = RESULTS / f"q{number + 1:02d}.json"
    saved: dict = json.loads(path.read_text()) if path.exists() else {}
    saved.update(question=problem, background=background)

    async def step(name: str, work: Callable[[], Awaitable[dict]]) -> dict:
        if name not in saved:
            saved[name] = await work()
            path.write_text(json.dumps(saved, indent=1, default=str))
        return saved[name]

    async with limit:
        try:
            ours = await step("pipeline", lambda: pipeline(graph, path.stem, problem, background))
            alone = await step("solo", lambda: solo(llm, search, problem, background))
            same = await step(
                "same_evidence",
                lambda: same_evidence(llm, problem, background, ours["options"], ours["findings"]),
            )

            async def judged() -> dict:
                vs_solo, vs_same = await asyncio.gather(
                    judge_pair(judge, problem, background, ours["decision"], alone["decision"]),
                    judge_pair(judge, problem, background, ours["decision"], same["decision"]),
                )
                return {"vs_solo": vs_solo, "vs_same_evidence": vs_same}

            await step("judgments", judged)
        except Exception as exc:  # one bad question must not stop the others
            print(f"{path.stem} FAILED {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            return None
    print(
        f"{path.stem} vs solo: {saved['judgments']['vs_solo']['result']:6} "
        f"vs same evidence: {saved['judgments']['vs_same_evidence']['result']}",
        flush=True,
    )
    return saved


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=len(QUESTIONS))
    parser.add_argument("--at-once", type=int, default=4)
    args = parser.parse_args()

    settings = get_settings()
    RESULTS.mkdir(exist_ok=True)
    llm, search = get_llm(), get_web_search()
    judge = LLM(
        init_chat_model(
            JUDGE_MODEL,
            model_provider="anthropic",
            api_key=settings.anthropic_api_key,
            max_tokens=8000,
            timeout=120,
        )
    )
    graph = build_graph(llm, search).compile(checkpointer=InMemorySaver())
    limit = asyncio.Semaphore(args.at_once)
    done = await asyncio.gather(
        *(evaluate(n, graph, llm, judge, search, limit) for n in range(args.limit))
    )
    results = [r for r in done if r]
    if not results:
        raise SystemExit("No question finished.")
    summary = summarize(results)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1))
    (HERE / "RESULTS.md").write_text(
        markdown(summary, settings.llm_model, JUDGE_MODEL, date.today().isoformat())
    )
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
