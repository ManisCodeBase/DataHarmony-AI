"""Application settings using Pydantic Settings."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Application
    app_env: str = Field(default="development", alias="APP_ENV")
    port: int = Field(default=5000, alias="PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5433/mcp_demo",
        alias="DATABASE_URL",
    )

    # --- LLM Provider Selection ---
    # Set LLM_PROVIDER=openai  to use direct OpenAI API key.
    # Set LLM_PROVIDER=azure   to use Azure OpenAI (enterprise).
    llm_provider: str = Field(default="openai", alias="LLM_PROVIDER")

    # Direct OpenAI
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o", alias="OPENAI_MODEL")
    openai_mini_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MINI_MODEL")

    # Azure OpenAI (kept for future use / enterprise deployment)
    azure_openai_endpoint: str = Field(default="", alias="AZURE_OPENAI_ENDPOINT")
    azure_openai_api_key: str = Field(default="", alias="AZURE_OPENAI_API_KEY")
    azure_openai_deployment: str = Field(default="gpt-4o", alias="AZURE_OPENAI_DEPLOYMENT")
    azure_openai_api_version: str = Field(
        default="2024-02-15-preview", alias="AZURE_OPENAI_API_VERSION"
    )

    # MCP Server URLs
    salesforce_mcp_url: str = Field(default="http://localhost:4000/sse", alias="SALESFORCE_MCP_URL")
    sap_mcp_url: str = Field(default="http://localhost:4001/sse", alias="SAP_MCP_URL")
    workday_mcp_url: str = Field(default="http://localhost:4002/sse", alias="WORKDAY_MCP_URL")
    jira_mcp_url: str = Field(default="http://localhost:4003/sse", alias="JIRA_MCP_URL")

    # Local MCP (Stdio)
    local_mcp_command: str = Field(default="python", alias="LOCAL_MCP_COMMAND")
    local_mcp_args: str = Field(
        default="-m mcp_servers.local.server", alias="LOCAL_MCP_ARGS"
    )

    # Observability
    applicationinsights_connection_string: str = Field(
        default="", alias="APPLICATIONINSIGHTS_CONNECTION_STRING"
    )

    # Reports
    reports_dir: str = Field(default="./reports", alias="REPORTS_DIR")
    report_retention_days: int = Field(default=30, alias="REPORT_RETENTION_DAYS")

    # Feature 006 — True Agentic System
    hub_mode: str = Field(
        default="legacy",
        alias="HUB_MODE",
        description="Controls which features of feature 006 are active. "
                    "Values: legacy | v6_memory | v6_hitl | v6_planexec | v6_synthesis | v6",
    )
    langgraph_checkpoint_url: str = Field(
        default="",
        alias="LANGGRAPH_CHECKPOINT_URL",
        description="PostgreSQL connection string for AsyncPostgresSaver. "
                    "Example: postgresql://user:pass@localhost:5433/mcp_demo",
    )
    langchain_tracing_v2: bool = Field(
        default=False,
        alias="LANGCHAIN_TRACING_V2",
        description="Enable LangSmith tracing (optional).",
    )

    # CORS
    allowed_origins: str = Field(
        default="http://localhost:3000", alias="ALLOWED_ORIGINS"
    )

    model_config = {"env_file": ".env", "populate_by_name": True}

    # --- HUB_MODE helpers ---
    _VALID_HUB_MODES: frozenset[str] = frozenset(
        {"legacy", "v6_memory", "v6_hitl", "v6_planexec", "v6_synthesis", "v6"}
    )
    _MODE_RANK: dict[str, int] = {
        "legacy": 0,
        "v6_memory": 1,
        "v6_hitl": 2,
        "v6_planexec": 3,
        "v6_synthesis": 4,
        "v6": 5,
    }

    def validate_hub_mode(self) -> None:
        """Raise ValueError if HUB_MODE is not one of the 6 valid values."""
        if self.hub_mode not in self._VALID_HUB_MODES:
            raise ValueError(
                f"HUB_MODE='{self.hub_mode}' is not valid. "
                f"Must be one of: {sorted(self._VALID_HUB_MODES)}"
            )

    def hub_mode_at_least(self, mode: str) -> bool:
        """Return True when the active mode is >= the given mode in the rollout order."""
        return self._MODE_RANK.get(self.hub_mode, 0) >= self._MODE_RANK.get(mode, 0)

    @property
    def checkpointer_enabled(self) -> bool:
        """True when AsyncPostgresSaver should be wired (v6_memory and above)."""
        return self.hub_mode_at_least("v6_memory") and bool(self.langgraph_checkpoint_url)

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    @property
    def use_azure(self) -> bool:
        return self.llm_provider.lower() == "azure"


settings = Settings()
