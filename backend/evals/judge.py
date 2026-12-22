"""Blind pairwise judging.

Each pair is judged twice, with the two answers in swapped positions. An answer wins only if
the judge prefers it in both positions. Anything else is a tie, which removes position bias.
"""

import asyncio
from typing import Literal

from pydantic import BaseModel

from app.llm import StructuredLLM

RUBRIC = """You compare two written recommendations for the same decision. You do not know how
either was produced, and it does not matter. Judge which would serve the person who has to decide:

- It is right for this specific situation, using the background given.
- Its claims are supported and it does not overstate what is known.
- It deals honestly with the strongest objection.
- Its next step is concrete and proportionate.

Length is not quality. If neither is clearly better, answer "tie"."""


class Verdict(BaseModel):
    reasoning: str
    better: Literal["A", "B", "tie"]


def combine(ours_shown_first: str, ours_shown_second: str) -> str:
    """ours_shown_first: the verdict when ours was A. ours_shown_second: when ours was B."""
    if (ours_shown_first, ours_shown_second) == ("A", "B"):
        return "ours"
    if (ours_shown_first, ours_shown_second) == ("B", "A"):
        return "theirs"
    return "tie"


async def judge_pair(
    llm: StructuredLLM, problem: str, background: str, ours: str, theirs: str
) -> dict:
    async def ask(a: str, b: str) -> Verdict:
        prompt = (
            f"Decision problem: {problem}\nBackground: {background or 'none given'}\n\n"
            f"Recommendation A:\n{a}\n\nRecommendation B:\n{b}"
        )
        return (await llm.structured(Verdict, RUBRIC, prompt)).value

    first, second = await asyncio.gather(ask(ours, theirs), ask(theirs, ours))
    return {
        "result": combine(first.better, second.better),
        "ours_shown_first": first.model_dump(),
        "ours_shown_second": second.model_dump(),
    }
