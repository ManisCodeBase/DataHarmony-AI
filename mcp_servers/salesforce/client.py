"""HTTP client for the Salesforce MCP server — re-exports shared helpers."""

from shared.mcp_client import api_get, api_post, api_patch  # noqa: F401

__all__ = ["api_get", "api_post", "api_patch"]
