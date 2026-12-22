"""Sign in and out."""

import hmac

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from app.api import security

router = APIRouter()


class Login(BaseModel):
    password: str


@router.get("/session")
async def session(request: Request) -> dict:
    """Whether this API needs a sign-in, and whether the caller has one."""
    required = bool(security.get_settings().access_password)
    return {"required": required, "signed_in": security.signed_in(request)}


@router.post("/login", status_code=204)
async def login(body: Login, request: Request, response: Response) -> None:
    settings = security.get_settings()
    security.limited(request.app.state.login_limiter, request, "sign-in attempts")
    expected = settings.access_password
    if not expected or not hmac.compare_digest(body.password.encode(), expected.encode()):
        raise HTTPException(401, "Wrong password")
    response.set_cookie(
        security.COOKIE,
        security.issue_session(settings.secret_key, settings.session_hours),
        max_age=settings.session_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
    )


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie(security.COOKIE)
