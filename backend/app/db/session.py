"""Async SQLAlchemy session factory."""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings


def get_engine():
    return create_async_engine(get_settings().database_url, echo=False)


def get_session_factory(engine) -> async_sessionmaker:
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncSession:
    """FastAPI dependency — yields a DB session per request."""
    engine = get_engine()
    factory = get_session_factory(engine)
    async with factory() as session:
        yield session
