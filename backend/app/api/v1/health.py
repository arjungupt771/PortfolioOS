import logging
from fastapi import APIRouter
from pydantic import BaseModel
from redis.asyncio import from_url as redis_from_url
from sqlalchemy import text

from app.config import get_settings
from app.database.connection import AsyncSessionLocal

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    app_name: str
    environment: str
    database: str
    redis: str
    llm_providers: dict[str, bool]


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Verify database, Redis, and LLM provider configuration status."""
    settings = get_settings()

    db_status = "ok"
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)
        db_status = "unavailable"

    redis_status = "ok"
    try:
        client = redis_from_url(settings.redis_url, socket_connect_timeout=1.5)
        await client.ping()
        await client.aclose()
    except Exception as exc:
        logger.warning("Redis health check failed: %s", exc)
        redis_status = "unavailable"

    overall = "ok" if db_status == "ok" and redis_status == "ok" else "degraded"

    return HealthResponse(
        status=overall,
        app_name=settings.app_name,
        environment=settings.environment,
        database=db_status,
        redis=redis_status,
        llm_providers={
            "gemini": bool(settings.gemini_api_key),
            "groq": bool(settings.groq_api_key),
        },
    )
