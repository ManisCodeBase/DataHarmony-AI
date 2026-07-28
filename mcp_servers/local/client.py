"""
HTTP client for the Local MCP server.

Re-exports the shared helpers pre-bound to nothing — callers pass
``base_url`` explicitly (from Settings).  OTel trace propagation is
handled inside ``shared.mcp_client``.
"""

from shared.mcp_client import api_get  # noqa: F401 — re-export

__all__ = ["api_get"]
