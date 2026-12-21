"""Shared fixtures: in-memory database, scripted LLM, and an app wired to both."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.communication.message_bus import EventBus
from app.db.models import Base
from app.main import create_app
from app.orchestration.master_orchestrator import MasterOrchestrator
from app.platform.decision_store import DecisionStore
from tests.fakes import fake_search
from tests.scripted import scripted_llm


@asynccontextmanager
async def open_store(folder: Path) -> AsyncIterator[DecisionStore]:
    # A file, not :memory:, so concurrent decisions each get their own connection
    engine = create_async_engine(f"sqlite+aiosqlite:///{folder / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield DecisionStore(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


@pytest.fixture
async def store(tmp_path) -> AsyncIterator[DecisionStore]:
    async with open_store(tmp_path) as opened:
        yield opened


@pytest.fixture
def make_client(tmp_path):
    """client = make_client(llm): the real app on SQLite with the given LLM."""
    open_clients = []

    def build(llm=None) -> TestClient:
        @asynccontextmanager
        async def lifespan(app):
            async with open_store(tmp_path) as opened:
                app.state.orchestrator = MasterOrchestrator(
                    llm or scripted_llm(), fake_search, InMemorySaver(), opened, EventBus()
                )
                yield
                await app.state.orchestrator.shutdown()

        client = TestClient(create_app(lifespan))
        client.__enter__()
        open_clients.append(client)
        return client

    yield build
    for client in open_clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()
