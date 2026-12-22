"""V1 API router — aggregates all endpoint modules."""

from fastapi import APIRouter

from app.api.v1 import decisions, health, websocket

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(decisions.router, prefix="/decisions", tags=["decisions"])
router.include_router(websocket.router, tags=["streaming"])
