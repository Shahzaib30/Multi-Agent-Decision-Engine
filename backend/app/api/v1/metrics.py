"""Totals in the Prometheus text format, read from the database on each request."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import PlainTextResponse

from app.api.security import require_metrics_access

router = APIRouter()


@router.get(
    "/metrics", response_class=PlainTextResponse, dependencies=[Depends(require_metrics_access)]
)
async def metrics(request: Request) -> str:
    totals = await request.app.state.orchestrator.store.totals()
    by_status = totals["by_status"]
    lines = ["# HELP made_decisions Decisions by status.", "# TYPE made_decisions gauge"]
    lines += [f'made_decisions{{status="{s}"}} {n}' for s, n in sorted(by_status.items())]
    lines += [
        "# HELP made_reviews_waiting Decisions waiting for a human review.",
        "# TYPE made_reviews_waiting gauge",
        f"made_reviews_waiting {by_status.get('awaiting_human', 0)}",
        "# HELP made_tokens_total Tokens used by all decisions.",
        "# TYPE made_tokens_total counter",
        f"made_tokens_total {totals['tokens']}",
        "# HELP made_cost_usd_total Cost of all decisions whose model prices are known.",
        "# TYPE made_cost_usd_total counter",
        f"made_cost_usd_total {totals['cost_usd']}",
        "# HELP made_decision_seconds_total Time spent running decisions.",
        "# TYPE made_decision_seconds_total counter",
        f"made_decision_seconds_total {totals['seconds']}",
    ]
    return "\n".join(lines) + "\n"
