"""
Local MCP server entry point.

Transport: Stdio (spawned as subprocess by the Hub).
Set ``MCP_TRANSPORT=stdio`` (default) in the environment.

Usage:
    python -m mcp_servers.local.server
"""

import os

from fastmcp import FastMCP

from shared.otel.setup import init_telemetry

from .settings import Settings
from .tools import register_tools

settings = Settings()
init_telemetry("local-mcp-server")

mcp = FastMCP(name="local-mcp-server")
register_tools(mcp)

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(
            transport="sse",
            host="0.0.0.0",
            port=int(os.getenv("MCP_PORT", "8000")),
        )
