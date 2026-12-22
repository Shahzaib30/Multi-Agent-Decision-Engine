"""Sign-in, sessions and rate limits.

The app has one shared password (ACCESS_PASSWORD). Signing in sets a signed, HttpOnly cookie.
With no password set the API is open, which is meant for local development only.
"""

import hashlib
import hmac
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import HTTPException
from starlette.requests import HTTPConnection, Request

from app.config import DEFAULT_SECRET_KEY, Settings, get_settings

COOKIE = "made_session"


def _sign(expires: int, secret: str) -> str:
    return hmac.new(secret.encode(), str(expires).encode(), hashlib.sha256).hexdigest()


def issue_session(secret: str, hours: int, now: float | None = None) -> str:
    expires = int(now if now is not None else time.time()) + hours * 3600
    return f"{expires}.{_sign(expires, secret)}"


def session_is_valid(token: str | None, secret: str, now: float | None = None) -> bool:
    expires, _, signature = (token or "").partition(".")
    if not expires.isdigit() or not hmac.compare_digest(signature, _sign(int(expires), secret)):
        return False
    return int(expires) > (now if now is not None else time.time())


def signed_in(connection: HTTPConnection) -> bool:
    """True for a valid session, or for anyone when no password is set."""
    settings = get_settings()
    if not settings.access_password:
        return True
    return session_is_valid(connection.cookies.get(COOKIE), settings.secret_key)


def require_session(request: Request) -> None:
    if not signed_in(request):
        raise HTTPException(401, "Sign in first")


def require_metrics_access(request: Request) -> None:
    """A session, or the METRICS_TOKEN as a bearer token so Prometheus can read without one."""
    token = get_settings().metrics_token
    sent = request.headers.get("authorization", "")
    if token and hmac.compare_digest(sent.encode(), f"Bearer {token}".encode()):
        return
    require_session(request)


class RateLimiter:
    """At most `limit` requests per client in any window of `seconds`. Kept in memory."""

    def __init__(self, limit: int, seconds: int, clock: Callable[[], float] = time.monotonic):
        self.limit, self.seconds, self._clock = limit, seconds, clock
        self._seen: dict[str, deque[float]] = defaultdict(deque)

    def wait_for(self, client: str) -> int:
        """Count a request. 0 if it may go ahead, else the seconds until it may."""
        now, seen = self._clock(), self._seen[client]
        while seen and seen[0] <= now - self.seconds:
            seen.popleft()
        if len(seen) >= self.limit:
            return max(1, round(seen[0] + self.seconds - now))
        seen.append(now)
        return 0


def limited(limiter: RateLimiter, request: Request, what: str) -> None:
    client = request.client.host if request.client else "unknown"
    wait = limiter.wait_for(client)
    if wait:
        raise HTTPException(
            429, f"Too many {what}. Try again in {wait} seconds.", {"Retry-After": str(wait)}
        )


def limit_new_decisions(request: Request) -> None:
    limited(request.app.state.decision_limiter, request, "new decisions")


def refuse_unsafe_production(settings: Settings) -> None:
    if not settings.is_production:
        return
    if not settings.access_password:
        raise RuntimeError("ACCESS_PASSWORD must be set in production, or the API is open.")
    if settings.secret_key == DEFAULT_SECRET_KEY:
        raise RuntimeError("SECRET_KEY must be changed in production. It signs the sessions.")
