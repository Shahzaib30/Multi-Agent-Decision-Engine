"""V1 API router — aggregates all endpoint modules."""

from fastapi import APIRouter, Depends

from app.api.security import require_session
from app.api.v1 import auth, decisions, health, metrics, websocket

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(metrics.router, tags=["monitoring"])
router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(
    decisions.router,
    prefix="/decisions",
    tags=["decisions"],
    dependencies=[Depends(require_session)],
)
router.include_router(websocket.router, tags=["streaming"])
