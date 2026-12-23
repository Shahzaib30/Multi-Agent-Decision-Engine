"""Numbered sources. Each decision has one list; text cites it as [3] or [1, 4]."""

import re
from collections.abc import Callable

from app.agents.base import AgentResult

_CITATION = re.compile(r"\s*\[(\d+(?:\s*,\s*\d+)*)\]")


def _renumber(text: str, new_number: Callable[[int], int | None]) -> str:
    """Rewrite every citation. Numbers that map to None are dropped, empty brackets removed."""

    def swap(match: re.Match) -> str:
        kept = [new_number(int(n)) for n in match.group(1).split(",")]
        kept = [str(n) for n in kept if n is not None]
        return f" [{', '.join(kept)}]" if kept else ""

    lead = text[: len(text) - len(text.lstrip())]
    rewritten = _CITATION.sub(swap, text)
    return lead + rewritten.lstrip() if text.lstrip().startswith("[") else rewritten


def clean_citations(text: str, valid: set[int]) -> str:
    """Remove citations of sources that are not in the list, so no link leads nowhere."""
    return _renumber(text, lambda n: n if n in valid else None)


class SourceList:
    """The sources of one decision. Each research task numbers its own results from 1; adding
    its result here gives every URL one number for the whole decision and rewrites the text."""

    def __init__(self) -> None:
        self.items: list[dict] = []
        self._number_of: dict[str, int] = {}

    def add(self, result: AgentResult) -> AgentResult:
        if not result.source_details:
            return result
        local_to_global: dict[int, int] = {}
        details = []
        for source in result.source_details:
            number = self._number_of.get(source["url"])
            if number is None:
                number = len(self.items) + 1
                self._number_of[source["url"]] = number
                self.items.append({**source, "number": number})
            elif source["reliability"] and not self.items[number - 1]["reliability"]:
                # An earlier task found this page but did not use it; keep this task's rating
                self.items[number - 1].update(reliability=source["reliability"], why=source["why"])
            local_to_global[source["number"]] = number
            details.append({**source, "number": number})
        return result.model_copy(
            update={
                "output": _renumber(result.output, local_to_global.get),
                "reasoning_steps": [
                    _renumber(step, local_to_global.get) for step in result.reasoning_steps
                ],
                "source_details": details,
            }
        )


def format_sources(sources: list[dict]) -> str:
    return "\n".join(
        f"[{s['number']}] {s['title']} ({s['reliability'] or 'unrated'} reliability)"
        for s in sources
    )
