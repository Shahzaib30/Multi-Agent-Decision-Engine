"""Application configuration — reads from environment variables / .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SECRET_KEY = "change_this_in_production"


class Settings(BaseSettings):
    # .env lives in the project root, next to .env.example
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    # LLM
    llm_provider: str = "deepseek"  # any langchain init_chat_model provider
    llm_model: str = "deepseek-flash"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 16000  # includes the model's thinking, not only its answer
    deepseek_api_key: str = ""
    anthropic_api_key: str = ""
    # Debaters that use a different model, as JSON: {"risk": "anthropic:claude-opus-5-5"}
    debater_models: dict[str, str] = {}
    # True: each debater runs one web search of its own before the debate
    debate_private_research: bool = False

    # Database
    database_url: str = "postgresql+psycopg://made:made@localhost:5432/made_db"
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
    human_gate_timeout_seconds: int = 86400  # an unanswered review expires after this

    # App
    app_env: str = "development"
    app_port: int = 8000
    secret_key: str = DEFAULT_SECRET_KEY  # signs the session cookie
    access_password: str = ""  # empty: no sign-in, for local development only
    session_hours: int = 24
    decisions_per_hour: int = 20  # per client address
    login_attempts_per_minute: int = 5
    metrics_token: str = ""  # lets Prometheus read /metrics when a password is set
    cors_origins: list[str] = ["http://localhost:3000"]

    @property
    def checkpoint_url(self) -> str:
        """The database URL in plain libpq form, for the LangGraph checkpointer."""
        return self.database_url.replace("+psycopg", "", 1)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
