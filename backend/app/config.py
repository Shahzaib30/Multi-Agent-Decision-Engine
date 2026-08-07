"""Application configuration — reads from environment variables / .env file."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM
    anthropic_api_key: str
    llm_model: str = "claude-sonnet-4-6"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 4096

    # Database
    database_url: str = "postgresql+asyncpg://made:made@localhost:5432/made_db"
    redis_url: str = "redis://localhost:6379/0"

    # Vector DB
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_collection: str = "made_episodic"

    # Tools
    tavily_api_key: str = ""
    e2b_api_key: str = ""

    # Observability
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    langchain_api_key: str = ""
    langchain_tracing_v2: bool = False
    langchain_project: str = "MADE"

    # Human Gate
    slack_webhook_url: str = ""
    human_gate_risk_threshold: float = 8.0
    human_gate_confidence_floor: float = 0.60
    human_gate_timeout_seconds: int = 3600

    # App
    app_env: str = "development"
    app_port: int = 8000
    secret_key: str = "change_this_in_production"
    cors_origins: list[str] = ["http://localhost:3000"]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
