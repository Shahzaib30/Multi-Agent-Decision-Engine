"""FastAPI application entry point — Client Layer."""

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.api.security import RateLimiter, refuse_unsafe_production
from app.api.v1.router import router as v1_router
from app.communication.message_bus import EventBus
from app.config import get_settings
from app.db.session import get_engine, get_session_factory
from app.llm import debater_llms, get_llm
from app.orchestration.master_orchestrator import MasterOrchestrator
from app.platform.decision_store import DecisionStore
from app.tools.web_search import get_web_search


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Connect to Postgres, build the orchestrator, and continue any interrupted decisions."""
    settings = get_settings()
    engine = get_engine()
    # A pool, so a dropped connection is replaced instead of breaking every later decision
    pool = AsyncConnectionPool(
        settings.checkpoint_url,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        open=False,
    )
    async with pool:
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()
        orchestrator = MasterOrchestrator(
            get_llm(),
            get_web_search(),
            checkpointer,
            DecisionStore(get_session_factory(engine)),
            EventBus(),
            voices=debater_llms(),
            private_research=settings.debate_private_research,
            review_timeout_seconds=settings.human_gate_timeout_seconds,
        )
        app.state.orchestrator = orchestrator
        await orchestrator.recover()
        orchestrator.spawn(orchestrator.watch_reviews())
        yield
        await orchestrator.shutdown()
    await engine.dispose()


def create_app(
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]] = lifespan,
) -> FastAPI:
    settings = get_settings()
    refuse_unsafe_production(settings)

    app = FastAPI(
        title="MADE — Multi-Agent Decision Engine",
        description="AI agents that research, debate and vote on a decision.",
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

    app.state.decision_limiter = RateLimiter(settings.decisions_per_hour, 3600)
    app.state.login_limiter = RateLimiter(settings.login_attempts_per_minute, 60)
    app.include_router(v1_router, prefix="/api/v1")
    return app


app = create_app()
