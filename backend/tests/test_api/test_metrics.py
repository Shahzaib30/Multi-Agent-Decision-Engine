"""Numbers for Prometheus."""

import pytest

from app.api import security
from app.config import Settings
from tests.test_usage import counting


def decide(client) -> None:
    trace_id = client.post(
        "/api/v1/decisions/", json={"problem": "Should we launch this year?"}
    ).json()["trace_id"]
    with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
        while ws.receive_json()["event_type"] != "decision_stored":
            pass


def test_metrics_count_decisions_tokens_and_cost(make_client):
    llm = counting()
    client = make_client(llm)
    decide(client)
    answer = client.get("/api/v1/metrics")
    assert answer.status_code == 200
    assert answer.headers["content-type"].startswith("text/plain")
    lines = answer.text.splitlines()
    assert 'made_decisions{status="completed"} 1' in lines
    assert f"made_tokens_total {10 * len(llm.calls)}" in lines
    assert any(line.startswith("made_cost_usd_total 0.0") for line in lines)
    assert "made_reviews_waiting 0" in lines


def test_metrics_are_empty_before_any_decision(client):
    lines = client.get("/api/v1/metrics").text.splitlines()
    assert "made_tokens_total 0" in lines and "made_reviews_waiting 0" in lines


@pytest.fixture
def locked(monkeypatch, make_client):
    settings = Settings(_env_file=None, access_password="open-sesame", metrics_token="scrape-me")
    monkeypatch.setattr(security, "get_settings", lambda: settings)
    return make_client()


def test_locked_metrics_need_the_token_or_a_session(locked):
    assert locked.get("/api/v1/metrics").status_code == 401
    wrong = {"Authorization": "Bearer nope"}
    assert locked.get("/api/v1/metrics", headers=wrong).status_code == 401
    right = {"Authorization": "Bearer scrape-me"}
    assert locked.get("/api/v1/metrics", headers=right).status_code == 200
    assert (
        locked.get("/api/v1/decisions/", headers=right).status_code == 401
    )  # token is for metrics only
    locked.post("/api/v1/auth/login", json={"password": "open-sesame"})
    assert locked.get("/api/v1/metrics").status_code == 200
