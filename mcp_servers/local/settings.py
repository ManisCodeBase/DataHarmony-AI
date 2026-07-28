"""Settings for the Local MCP server (company-backend proxy)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # URL of the company-backend FastAPI service (Feature 002)
    api_url: str = "http://localhost:8000"
    otel_endpoint: str = "http://localhost:4317"
    log_level: str = "INFO"
