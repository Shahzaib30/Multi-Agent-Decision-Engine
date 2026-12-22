"""The Slack message sent when a decision needs a review."""

import httpx
import pytest

from app.config import Settings
from app.platform import human_gate


@pytest.fixture
def slack(monkeypatch):
    """Point the webhook at a fake Slack. Returns the list of requests it received."""
    received: list[httpx.Request] = []
    answer = {"status": 200}

    def handler(request: httpx.Request) -> httpx.Response:
        received.append(request)
        return httpx.Response(answer["status"])

    settings = Settings(_env_file=None, slack_webhook_url="https://hooks.slack.test/T/B/x")
    monkeypatch.setattr(human_gate, "get_settings", lambda: settings)
    real = httpx.AsyncClient
    monkeypatch.setattr(
        human_gate.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler), **kw),
    )
    received_and_answer = (received, answer)
    return received_and_answer


async def test_the_message_names_the_decision_and_the_reasons(slack):
    import json

    received, _ = slack
    await human_gate.notify_reviewers("trace-1", "Launch in March.", ["Risk is 8 out of 10"])
    assert len(received) == 1
    assert str(received[0].url) == "https://hooks.slack.test/T/B/x"
    text = json.loads(received[0].content)["text"]
    assert "trace-1" in text and "Risk is 8 out of 10" in text and "Launch in March." in text


async def test_a_failing_slack_does_not_fail_the_decision(slack):
    received, answer = slack
    answer["status"] = 500
    await human_gate.notify_reviewers("trace-1", "Launch.", ["reason"])  # must not raise
    assert len(received) == 1


async def test_nothing_is_sent_without_a_webhook(monkeypatch):
    settings = Settings(_env_file=None, slack_webhook_url="")
    monkeypatch.setattr(human_gate, "get_settings", lambda: settings)

    def refuse(**kw):
        raise AssertionError("no request expected")

    monkeypatch.setattr(human_gate.httpx, "AsyncClient", refuse)
    await human_gate.notify_reviewers("trace-1", "Launch.", ["reason"])
