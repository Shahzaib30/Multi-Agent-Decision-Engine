"""FastAPI application entry point — Client Layer."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api.v1.router import router as v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    settings = get_settings()
    print(f"[MADE] Starting in {settings.app_env} mode")
    # TODO: initialise DB pool, Redis connection, ChromaDB client
    yield
    # TODO: close connections on shutdown
    print("[MADE] Shutting down")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="MADE — Multi-Agent Decision Engine",
        description="Production-grade multi-agent system for complex decision making.",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if not settings.is_production else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(v1_router, prefix="/api/v1")
    return app


app = create_app()
