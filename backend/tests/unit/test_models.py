import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from app.database.connection import Base
import app.database.models  # noqa: F401


async def test_all_models_create_cleanly_in_sqlite():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    assert "users" in Base.metadata.tables
    assert "repositories" in Base.metadata.tables
    assert "projects" in Base.metadata.tables
    assert "content_versions" in Base.metadata.tables
    assert "agent_runs" in Base.metadata.tables
    await engine.dispose()
