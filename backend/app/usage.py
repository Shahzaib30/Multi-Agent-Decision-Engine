"""Token counts per model, split into input and output, and what they cost.

A graph node runs inside `metering()`. Every model call made while it runs is added to that
meter, including calls made in parallel tasks, and the node returns the total with its update.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

Usage = dict[str, dict[str, int]]  # model -> {"input_tokens": n, "output_tokens": n}

# US dollars per million tokens: (input, output). Matched by the start of the model name.
PRICES: dict[str, tuple[float, float]] = {
    "claude-fable-5-2": (8.00, 40.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

_meter: ContextVar[Usage | None] = ContextVar("usage_meter", default=None)


@contextmanager
def metering() -> Iterator[Usage]:
    used: Usage = {}
    token = _meter.set(used)
    try:
        yield used
    finally:
        _meter.reset(token)


def record(model: str, input_tokens: int, output_tokens: int) -> None:
    used = _meter.get()
    if used is None:
        return
    entry = used.setdefault(model, {"input_tokens": 0, "output_tokens": 0})
    entry["input_tokens"] += input_tokens
    entry["output_tokens"] += output_tokens


def add_usage(total: Usage | None, more: Usage | None) -> Usage:
    """Sum two usage records without changing either. Used as the graph state reducer."""
    result = {model: dict(counts) for model, counts in (total or {}).items()}
    for model, counts in (more or {}).items():
        entry = result.setdefault(model, {"input_tokens": 0, "output_tokens": 0})
        for direction, n in counts.items():
            entry[direction] = entry.get(direction, 0) + n
    return result


def cost_usd(usage: Usage | None) -> float | None:
    """The cost in US dollars, or None if nothing was used or a model's price is not known."""
    if not usage:
        return None
    total = 0.0
    for model, counts in usage.items():
        price = next((p for name, p in PRICES.items() if model.startswith(name)), None)
        if price is None:
            return None
        total += counts["input_tokens"] * price[0] + counts["output_tokens"] * price[1]
    return round(total / 1_000_000, 4)
