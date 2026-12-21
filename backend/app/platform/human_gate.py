"""
Human gate notifications. The pause itself is a LangGraph interrupt (see graph/nodes.py);
a reviewer answers with POST /api/v1/decisions/{trace_id}/review.
"""

import logging

import httpx

from app.config import get_settings

log = logging.getLogger(__name__)


async def notify_reviewers(trace_id: str, decision: str, reasons: list[str]) -> None:
    """Post to Slack when a webhook is configured. A failed post never fails the decision."""
    url = get_settings().slack_webhook_url
    if not url:
        return
    lines = "\n".join(f"• {r}" for r in reasons)
    text = f"*MADE needs a review* `{trace_id}`\n{lines}\n\n{decision}"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            (await client.post(url, json={"text": text})).raise_for_status()
    except httpx.HTTPError as exc:
        log.warning("Slack notification for %s failed: %s", trace_id, exc)
