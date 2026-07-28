"""
Workday MCP server entry point.

Transport: SSE on port 4002.

Usage:
    python -m mcp_servers.workday.server
"""

import os

from fastmcp import FastMCP

from shared.otel.setup import init_telemetry

from .settings import Settings
from .tools import register_tools

settings = Settings()
init_telemetry("workday-mcp-server")

mcp = FastMCP(name="workday-mcp-server")
register_tools(mcp)

if __name__ == "__main__":
    mcp.run(
        transport="sse",
        host="0.0.0.0",
        port=int(os.getenv("MCP_PORT", str(settings.mcp_port))),
    )
