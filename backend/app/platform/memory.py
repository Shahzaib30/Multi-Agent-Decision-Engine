"""Memory — lessons from past decisions whose real outcome someone recorded.

Two steps. Word overlap picks a few past questions that look alike, which costs nothing. Then
one model call keeps only those whose outcome teaches something for the new question.
"""

import logging
import re
from collections.abc import Awaitable, Callable

from pydantic import BaseModel, Field

from app.llm import LLMOutputError, StructuredLLM

log = logging.getLogger(__name__)
LoadPast = Callable[[], Awaitable[list[dict]]]  # each: id, problem, decision, outcome

# Words that appear in most decision questions and say nothing about the topic
COMMON = set(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "has",
        "have",
        "how",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "our",
        "over",
        "per",
        "should",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "this",
        "to",
        "up",
        "us",
        "we",
        "what",
        "when",
        "which",
        "who",
        "will",
        "with",
        "would",
        "you",
        "your",
        "now",
        "new",
        "next",
        "year",
        "years",
        "month",
        "months",
        "quarter",
        "week",
        "weeks",
        "percent",
        "january",
        "february",
        "march",
        "april",
        "may",
        "june",
        "july",
        "august",
        "september",
        "october",
        "november",
        "december",
    ]
)
MIN_SHARED_WORDS = 2
MIN_OVERLAP = 0.34


def _words(text: str) -> set[str]:
    found = re.findall(r"[a-z][a-z-]+", text.lower())
    return {w.removesuffix("s") for w in found} - COMMON


def most_similar(problem: str, past: list[dict], limit: int = 5) -> list[dict]:
    """Past decisions that share topic words with the problem, closest first."""
    target = _words(problem)
    scored = []
    for p in past:
        theirs = _words(p["problem"])
        shared = len(target & theirs)
        overlap = shared / max(1, min(len(target), len(theirs)))
        if shared >= MIN_SHARED_WORDS and overlap >= MIN_OVERLAP:
            scored.append((overlap, shared, p))
    scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
    return [p for *_, p in scored[:limit]]


class Lesson(BaseModel):
    number: int = Field(description="The number of the past decision the lesson comes from")
    lesson: str = Field(
        min_length=1, description="What it teaches for the new decision, in one or two sentences"
    )


class Lessons(BaseModel):
    lessons: list[Lesson] = Field(default=[], description="Empty when no past decision applies")


SYSTEM_PROMPT = """You are the memory of a decision team. You are given a new decision problem and
a numbered list of past decisions, each with what was decided and what happened afterwards.

Keep a past decision only when its outcome teaches something that should change how the new
problem is handled. A similar topic is not enough. For each one you keep, write the lesson for
the new problem: what to repeat, what to avoid, or what to check first. Base it on what happened,
not on what was decided. If none applies, return an empty list."""


class Memory:
    def __init__(self, llm: StructuredLLM, load: LoadPast):
        self._llm = llm
        self._load = load

    async def recall(self, problem: str) -> tuple[list[dict], int]:
        """Lessons for this problem, and the tokens spent finding them. Never raises."""
        try:
            past = await self._load()
        except Exception:
            log.exception("Could not load past decisions; continuing without memory")
            return [], 0
        candidates = most_similar(problem, past)
        if not candidates:
            return [], 0
        listed = "\n\n".join(
            f"{n}. Problem: {c['problem']}\n   Decided: {c['decision']}\n   What happened: {c['outcome']}"
            for n, c in enumerate(candidates, 1)
        )
        user = f"New decision problem: {problem}\n\nPast decisions:\n{listed}"
        try:
            reply = await self._llm.structured(Lessons, SYSTEM_PROMPT, user)
        except LLMOutputError:
            return [], 0
        lessons = [
            {
                "decision_id": candidates[x.number - 1]["id"],
                "problem": candidates[x.number - 1]["problem"],
                "outcome": candidates[x.number - 1]["outcome"],
                "lesson": x.lesson,
            }
            for x in reply.value.lessons
            if 1 <= x.number <= len(candidates)
        ]
        return lessons, reply.tokens


def format_lessons(lessons: list[dict]) -> str:
    return "\n".join(
        f'- A similar past decision ("{x["problem"]}") turned out like this: {x["outcome"]} '
        f"Lesson: {x['lesson']}"
        for x in lessons
    )
