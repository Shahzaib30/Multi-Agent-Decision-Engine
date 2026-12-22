"""Decision endpoints, against the real app with a scripted LLM."""

from tests.scripted import scripted_llm

PROBLEM = {"problem": "Should we launch this quarter?"}


def submit(client, **extra) -> str:
    resp = client.post("/api/v1/decisions/", json={**PROBLEM, **extra})
    assert resp.status_code == 202
    assert resp.json()["status"] == "processing"
    return resp.json()["trace_id"]


def follow(client, trace_id) -> list[dict]:
    """Read the event stream until it closes or pauses for a human."""
    events = []
    with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
        while not events or events[-1]["event_type"] not in (
            "decision_stored",
            "error",
            "human_gate_fired",
        ):
            events.append(ws.receive_json())
    return events


def test_a_submitted_decision_streams_its_progress_then_can_be_read(client):
    trace_id = submit(client)
    kinds = [e["event_type"] for e in follow(client, trace_id)]
    assert kinds[0] == "plan_ready"
    assert kinds.count("agent_completed") == 3
    assert kinds.count("debate_round") == 6
    assert kinds.count("vote_cast") == 3
    assert kinds[-1] == "decision_stored"

    body = client.get(f"/api/v1/decisions/{trace_id}").json()
    assert body["status"] == "completed"
    assert body["final_decision"] == "Launch in Q3."
    assert body["created_at"].endswith("Z")
    assert len(body["agent_results"]) == 3


def test_connecting_late_replays_the_whole_stream(client):
    trace_id = submit(client)
    first = follow(client, trace_id)
    assert follow(client, trace_id) == first


def test_a_risky_decision_waits_for_review(make_client):
    client = make_client(scripted_llm(risk_score=9))
    trace_id = submit(client)
    assert follow(client, trace_id)[-1]["event_type"] == "human_gate_fired"

    review = client.post(
        f"/api/v1/decisions/{trace_id}/review", json={"approved": True, "reviewer": "sam"}
    )
    assert review.status_code == 202
    again = client.post(f"/api/v1/decisions/{trace_id}/review", json={"approved": True})
    assert again.status_code == 409

    with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
        while ws.receive_json()["event_type"] != "decision_stored":
            pass
    assert client.get(f"/api/v1/decisions/{trace_id}").json()["human_approved"] is True


def test_the_list_is_newest_first_with_a_total(client):
    ids = [submit(client) for _ in range(3)]
    for trace_id in ids:
        follow(client, trace_id)
    body = client.get("/api/v1/decisions/?limit=2").json()
    assert body["total"] == 3
    assert [d["id"] for d in body["decisions"]] == [ids[2], ids[1]]


def test_the_real_world_outcome_can_be_recorded(client):
    trace_id = submit(client)
    follow(client, trace_id)
    resp = client.post(
        f"/api/v1/decisions/{trace_id}/outcome", json={"outcome": "Sold out in a week"}
    )
    assert resp.status_code == 204
    assert (
        client.get(f"/api/v1/decisions/{trace_id}").json()["real_world_outcome"]
        == "Sold out in a week"
    )


def test_a_decision_can_be_submitted_without_debate(make_client):
    choose = {"choice": "Launch", "confidence": 0.9}
    client = make_client(scripted_llm(risk_score=2, confidence=0.9, Choice=lambda s, u: choose))
    resp = client.post(
        "/api/v1/decisions/", json={"problem": "Should we launch this year?", "debate": False}
    )
    trace_id = resp.json()["trace_id"]
    follow(client, trace_id)
    body = client.get(f"/api/v1/decisions/{trace_id}").json()
    assert body["debate_transcript"] == []
    assert body["vote_tally"]["resolution"] == "no_debate"
    assert body["status"] == "completed"


def test_a_review_nobody_answers_expires(make_client):
    from datetime import timedelta

    from app.db.models import utcnow

    client = make_client(scripted_llm(risk_score=9))
    trace_id = submit(client)
    assert follow(client, trace_id)[-1]["event_type"] == "human_gate_fired"
    orchestrator = client.app.state.orchestrator

    assert client.portal.call(orchestrator.expire_reviews) == []  # not overdue yet
    overdue = utcnow() + timedelta(days=30)
    assert client.portal.call(orchestrator.expire_reviews, overdue) == [trace_id]

    body = client.get(f"/api/v1/decisions/{trace_id}").json()
    assert body["status"] == "expired"
    assert body["human_gate_reviews"][-1]["outcome"] == "expired"
    late = client.post(f"/api/v1/decisions/{trace_id}/review", json={"approved": True})
    assert late.status_code == 409
    assert client.portal.call(orchestrator.expire_reviews, overdue) == []  # only once


def test_watchers_are_told_when_a_review_expires(make_client):
    from datetime import timedelta

    from app.db.models import utcnow

    client = make_client(scripted_llm(risk_score=9))
    trace_id = submit(client)
    follow(client, trace_id)
    orchestrator = client.app.state.orchestrator
    client.portal.call(orchestrator.expire_reviews, utcnow() + timedelta(days=30))
    with client.websocket_connect(f"/api/v1/ws/{trace_id}") as ws:
        last = ws.receive_json()
        while last["event_type"] != "decision_stored":
            last = ws.receive_json()
    assert last["payload"] == {"status": "expired"}


def test_unknown_decisions_are_404(client):
    assert client.get("/api/v1/decisions/nope").status_code == 404
    assert client.post("/api/v1/decisions/nope/outcome", json={"outcome": "x"}).status_code == 404


def test_a_too_short_problem_is_rejected(client):
    assert client.post("/api/v1/decisions/", json={"problem": "hm"}).status_code == 422
