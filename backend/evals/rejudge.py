"""Write the final decision again from saved debates, then judge it again.

    cd backend && .venv/bin/python -m evals.rejudge

Use this after changing the synthesizer. It reuses the saved research, debate and baseline
answers, so only the write-up changes. The first results stay in each file for comparison.
"""

import asyncio
import json
from datetime import date

from langchain.chat_models import init_chat_model

from app.agents.base import AgentResult
from app.agents.synthesizer_agent import SynthesizerAgent
from app.config import get_settings
from app.consensus.debate_protocol import DebateArgument
from app.llm import LLM, get_llm
from evals.judge import judge_pair
from evals.report import markdown, summarize
from evals.run import HERE, JUDGE_MODEL, RESULTS


async def again(path, writer: SynthesizerAgent, judge: LLM, limit: asyncio.Semaphore) -> dict:
    saved = json.loads(path.read_text())
    ours, problem, background = saved["pipeline"], saved["question"], saved["background"]
    async with limit:
        if "rewrite" not in saved:
            findings = [
                AgentResult(
                    task_id="", confidence=0, agent_type=f["agent_type"], output=f["output"]
                )
                for f in ours["findings"]
            ]
            debate = "\n".join(DebateArgument(**a).as_line() for a in ours["debate"])
            reply = await writer.write(problem, ours["winner"], findings, debate)
            saved["rewrite"] = {"decision": reply.value.decision, "tokens": reply.tokens}
            path.write_text(json.dumps(saved, indent=1, default=str))
        if "rewrite_judgments" not in saved:
            text = saved["rewrite"]["decision"]
            vs_solo, vs_same = await asyncio.gather(
                judge_pair(judge, problem, background, text, saved["solo"]["decision"]),
                judge_pair(judge, problem, background, text, saved["same_evidence"]["decision"]),
            )
            saved["rewrite_judgments"] = {"vs_solo": vs_solo, "vs_same_evidence": vs_same}
            path.write_text(json.dumps(saved, indent=1, default=str))
    print(path.stem, saved["rewrite_judgments"]["vs_same_evidence"]["result"], flush=True)
    return {**saved, "judgments": saved["rewrite_judgments"]}


async def main() -> None:
    settings = get_settings()
    judge = LLM(
        init_chat_model(
            JUDGE_MODEL,
            model_provider="anthropic",
            api_key=settings.anthropic_api_key,
            max_tokens=8000,
            timeout=120,
        )
    )
    limit = asyncio.Semaphore(6)
    writer = SynthesizerAgent(get_llm())
    results = await asyncio.gather(
        *(again(p, writer, judge, limit) for p in sorted(RESULTS.glob("q*.json")))
    )
    summary = summarize(results)
    (RESULTS / "summary_rewrite.json").write_text(json.dumps(summary, indent=1))
    note = (
        "\nThis is a second judging of the same saved runs. Only the final write-up was written\n"
        "again, after the synthesizer was told to write for a reader who has not seen the debate.\n"
        "Token and time figures are from the first run.\n"
    )
    report = markdown(summary, settings.llm_model, JUDGE_MODEL, date.today().isoformat())
    (HERE / "RESULTS-rewrite.md").write_text(report + note)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
