"""
Human Approval Gate — pauses the decision and notifies a human via Slack.
The orchestrator polls for the response (approve/reject) on a Redis key.
Timeout: configured via HUMAN_GATE_TIMEOUT_SECONDS.
"""

import httpx
from app.config import get_settings


class HumanApprovalGate:
    async def request_approval(self, trace_id: str, summary: str) -> bool | None:
        """
        Returns:
          True   — human approved
          False  — human rejected
          None   — timed out
        """
        settings = get_settings()
        if settings.slack_webhook_url:
            await self._notify_slack(trace_id, summary)
        # TODO: poll Redis key f"approval:{trace_id}" until response or timeout
        raise NotImplementedError

    async def _notify_slack(self, trace_id: str, summary: str) -> None:
        settings = get_settings()
        payload = {
            "text": f":robot_face: *MADE Human Gate*\nTrace: `{trace_id}`\n\n{summary}\n\nReply via API: `POST /api/v1/decisions/{trace_id}/approve`"
        }
        async with httpx.AsyncClient() as client:
            await client.post(settings.slack_webhook_url, json=payload)
