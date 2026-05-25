"""LangGraph AsyncPostgresSaver — single source of truth for conversation state."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import settings


def _sync_url() -> str:
    """Convert the SQLAlchemy async URL to a psycopg-compatible sync URL."""
    return settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")


@asynccontextmanager
async def get_checkpointer() -> AsyncGenerator[AsyncPostgresSaver, None]:
    async with AsyncPostgresSaver.from_conn_string(_sync_url()) as saver:
        yield saver
