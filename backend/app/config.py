from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "PortfolioOS"
    environment: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"

    # Database
    database_url: str = "postgresql+asyncpg://portfolioos:portfolioos@localhost:5432/portfolioos"
    database_url_sync: str = "postgresql+psycopg://portfolioos:portfolioos@localhost:5432/portfolioos"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM Providers
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    default_llm_provider: str = "gemini"

    # GitHub Integration
    github_client_id: str = ""
    github_client_secret: str = ""
    github_webhook_secret: str = ""
    github_personal_access_token: str = ""
    portfolio_repo_full_name: str = ""

    # CORS
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
