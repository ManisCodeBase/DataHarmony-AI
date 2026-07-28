"""Settings for the Salesforce MCP server."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    api_url: str = "http://localhost:5001"
    otel_endpoint: str = "http://localhost:4317"
    log_level: str = "INFO"
    mcp_port: int = 4000
