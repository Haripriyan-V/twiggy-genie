from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]  # twiggy genie/
BACKEND_DIR = Path(__file__).resolve().parents[2]  # twiggy genie/backend/
DEFAULT_DATASET_DIR = BASE_DIR / "dataset"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_NAME: str = "Twiggy Genie"
    API_V1_PREFIX: str = "/api"

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'twiggy_genie.db').as_posix()}"

    JWT_SECRET_KEY: str = "dev-twiggy-genie-secret-change-in-production-9f8e7d6c"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Delivery & Commerce parameters
    AVG_DELIVERY_SPEED_KMPH: float = 24.0
    DELIVERY_OVERHEAD_MINUTES: int = 6
    BASE_DELIVERY_FEE: float = 29.0
    FREE_DELIVERY_THRESHOLD: float = 499.0
    TAX_RATE: float = 0.05
    CONFIRMATION_TTL_SECONDS: int = 300
    HIGH_VALUE_THRESHOLD: float = 2000.0
    ENFORCE_LIVE_CLOCK_HOURS: bool = False

    # Order simulator
    ORDER_SIMULATOR_ENABLED: bool = True
    ORDER_SIMULATOR_INTERVAL_SECONDS: int = 10

    # AI Agent configuration
    LLM_PROVIDER: str = "auto"  # auto | anthropic | openai | gemini | groq | openrouter
    LLM_MODEL: str = ""
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""

    # Weather (optional bonus)
    OPENWEATHER_API_KEY: str = ""

    # MCP settings
    MCP_SERVER_URL: str = "http://localhost:8000/mcp"
    MCP_ALLOWED_HOSTS: str = "*"

    # Dataset path
    DATASET_DIR: str = str(DEFAULT_DATASET_DIR)

    @property
    def normalized_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://") :]
        if url.startswith("postgresql://") and "+psycopg2" not in url and "+asyncpg" not in url:
            return "postgresql+psycopg2://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origin_list(self) -> List[str]:
        raw = self.CORS_ORIGINS.strip()
        if not raw:
            return []
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
