from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.agent import router as agent_router
from app.api.v1.github import router as github_router
from app.api.v1.health import router as health_router
from app.api.v1.profile import router as profile_router
from app.api.v1.projects import router as projects_router
from app.api.v1.updates import router as updates_router
from app.config import get_settings
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize application resources on startup."""
    settings = get_settings()
    setup_logging(debug=settings.debug)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Autonomous AI-powered portfolio management platform",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(github_router, prefix="/api/v1")
    app.include_router(projects_router, prefix="/api/v1")
    app.include_router(profile_router, prefix="/api/v1")
    app.include_router(updates_router, prefix="/api/v1")
    app.include_router(agent_router, prefix="/api/v1")
    return app


app = create_app()
