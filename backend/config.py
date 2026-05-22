"""
Aura-Risk · backend/config.py
Settings loaded from environment variables via pydantic-settings.
"""
from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    OPENAI_API_KEY: str
    SERPER_API_KEY: str = ""
    TAVILY_API_KEY: str = ""
    SUPABASE_URL: str
    SUPABASE_SERVICE_KEY: str
    REDACTION_SECRET_KEY: str = "change-me-in-production"
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"


settings = Settings()  # type: ignore[call-arg]
