"""Sign-in, sessions and rate limits."""

import pytest

from app.api import security
from app.api.security import RateLimiter, issue_session, session_is_valid
from app.config import Settings

PROBLEM = {"problem": "Should we launch the product this year?"}


@pytest.fixture
def locked(monkeypatch, make_client):
    """An app that needs a password, with a low limit on new decisions."""
    settings = Settings(
        _env_file=None, access_password="open-sesame", secret_key="k", decisions_per_hour=2
    )
    from app import main

    monkeypatch.setattr(security, "get_settings", lambda: settings)
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    return make_client()


def sign_in(client, password="open-sesame"):
    return client.post("/api/v1/auth/login", json={"password": password})


def test_without_a_password_set_the_api_is_open(client):
    assert client.get("/api/v1/decisions/").status_code == 200
    assert client.get("/api/v1/auth/session").json() == {"required": False, "signed_in": True}


def test_a_locked_api_refuses_requests_without_a_session(locked):
    assert locked.get("/api/v1/decisions/").status_code == 401
    assert locked.post("/api/v1/decisions/", json=PROBLEM).status_code == 401
    assert locked.get("/api/v1/auth/session").json() == {"required": True, "signed_in": False}


def test_the_health_check_stays_open(locked):
    assert locked.get("/api/v1/health").status_code == 200


def test_the_right_password_opens_a_session(locked):
    assert sign_in(locked).status_code == 204
    assert locked.get("/api/v1/decisions/").status_code == 200
    assert locked.get("/api/v1/auth/session").json() == {"required": True, "signed_in": True}


def test_the_session_cookie_cannot_be_read_by_scripts(locked):
    cookie = sign_in(locked).headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_a_wrong_password_is_refused(locked):
    assert sign_in(locked, "guess").status_code == 401
    assert locked.get("/api/v1/decisions/").status_code == 401


def test_signing_out_ends_the_session(locked):
    sign_in(locked)
    assert locked.post("/api/v1/auth/logout").status_code == 204
    assert locked.get("/api/v1/decisions/").status_code == 401


def test_repeated_wrong_passwords_are_slowed_down(locked):
    answers = [sign_in(locked, "guess").status_code for _ in range(7)]
    assert answers[:5] == [401] * 5 and answers[5:] == [429, 429]
    assert sign_in(locked).status_code == 429  # even the right one has to wait


def test_the_live_stream_needs_a_session_too(locked):
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect), locked.websocket_connect("/api/v1/ws/anything"):
        pass


def test_new_decisions_are_limited_per_hour(locked):
    sign_in(locked)
    answers = [locked.post("/api/v1/decisions/", json=PROBLEM) for _ in range(3)]
    assert [a.status_code for a in answers] == [202, 202, 429]
    assert int(answers[2].headers["retry-after"]) > 0
    assert locked.get("/api/v1/decisions/").status_code == 200  # reading is not limited


def test_a_session_expires_and_cannot_be_forged():
    token = issue_session("secret", hours=1, now=1000)
    assert session_is_valid(token, "secret", now=1000 + 3599)
    assert not session_is_valid(token, "secret", now=1000 + 3601)
    assert not session_is_valid(token, "other-secret", now=1000)
    later = f"{1000 + 999999}.{token.split('.')[1]}"
    assert not session_is_valid(later, "secret", now=1000)
    assert not session_is_valid("garbage", "secret", now=1000)
    assert not session_is_valid(None, "secret", now=1000)


def test_the_rate_limiter_forgets_old_requests():
    now = [0.0]
    limiter = RateLimiter(limit=2, seconds=60, clock=lambda: now[0])
    assert limiter.wait_for("a") == 0 and limiter.wait_for("a") == 0
    assert limiter.wait_for("a") == 60
    assert limiter.wait_for("b") == 0  # each client has its own count
    now[0] = 61
    assert limiter.wait_for("a") == 0


def test_production_refuses_to_start_unprotected(monkeypatch):
    from app import main

    unsafe = Settings(_env_file=None, app_env="production")
    monkeypatch.setattr(main, "get_settings", lambda: unsafe)
    with pytest.raises(RuntimeError, match="ACCESS_PASSWORD"):
        main.create_app()
    weak = Settings(_env_file=None, app_env="production", access_password="pw")
    monkeypatch.setattr(main, "get_settings", lambda: weak)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        main.create_app()
