"""MCP Client Pool — thin wrapper around MultiServerMCPClient.

Replaces the custom stdio/SSE/reconnect machinery with the idiomatic
langchain-mcp-adapters approach.  MultiServerMCPClient is stateless:
each tool invocation opens a fresh MCP session, so there is no persistent
connection to manage or reconnect.
"""

import asyncio
import logging
import os
import pathlib
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import BaseTool

from mcp_clients.types import PoolHealth, ServerHealth
from settings import settings

# Project root is 3 directories above this file:
#   mcp_clients/pool.py → hub-backend/ → apps/ → <project root>
PROJECT_ROOT = str(pathlib.Path(__file__).resolve().parents[3])

logger = logging.getLogger(__name__)

SERVER_NAMES = ["local", "salesforce", "sap", "workday", "jira"]
EXPECTED_TOOL_COUNT = 32


class MCPClientPool:
    """Manages MCP tool discovery and health tracking via MultiServerMCPClient."""

    def __init__(self) -> None:
        self._client: MultiServerMCPClient | None = None
        self._tools: list[BaseTool] = []
        self._tool_map: dict[str, BaseTool] = {}
        self._server_tool_counts: dict[str, int] = dict.fromkeys(SERVER_NAMES, 0)
        self._server_errors: dict[str, str] = {}

    # ── Configuration ──────────────────────────────────────────────────────────

    def _server_configs(self) -> dict[str, dict]:
        local_args = settings.local_mcp_args.split()
        # The local MCP subprocess needs the project root in its working directory
        # and PYTHONPATH so it can import the mcp_servers package.
        local_env = {**os.environ, "PYTHONPATH": PROJECT_ROOT}
        return {
            "local": {
                "transport": "stdio",
                "command": settings.local_mcp_command,
                "args": local_args,
                "cwd": PROJECT_ROOT,
                "env": local_env,
            },
            "salesforce": {"transport": "sse", "url": settings.salesforce_mcp_url},
            "sap": {"transport": "sse", "url": settings.sap_mcp_url},
            "workday": {"transport": "sse", "url": settings.workday_mcp_url},
            "jira": {"transport": "sse", "url": settings.jira_mcp_url},
        }

    # ── Startup ────────────────────────────────────────────────────────────────

    async def initialize(self) -> None:
        """Probe each server individually, then build the main client from
        the servers that responded.  Unavailable servers degrade gracefully."""
        all_configs = self._server_configs()

        async def _probe(name: str, cfg: dict) -> tuple[str, int]:
            probe = MultiServerMCPClient({name: cfg})
            tools = await probe.get_tools(server_name=name)
            return name, len(tools)

        tasks = [_probe(name, cfg) for name, cfg in all_configs.items()]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        working: dict[str, dict] = {}
        for (name, cfg), result in zip(all_configs.items(), results):
            if isinstance(result, Exception):
                self._server_errors[name] = str(result)
                logger.warning("MCP server '%s' unavailable: %s", name, result)
            else:
                _, count = result
                self._server_tool_counts[name] = count
                working[name] = cfg

        if working:
            self._client = MultiServerMCPClient(working)
            self._tools = await self._client.get_tools()
            self._tool_map = {t.name: t for t in self._tools}

        logger.info(
            "MCPClientPool ready: %d/%d servers connected, %d tools available",
            len(working),
            len(all_configs),
            len(self._tools),
        )

    # ── Tool access ────────────────────────────────────────────────────────────

    def get_tools(self) -> list[BaseTool]:
        """Return all available tools as LangChain BaseTool objects."""
        return self._tools

    def get_tool_map(self) -> dict[str, BaseTool]:
        """Return {tool_name: BaseTool} mapping."""
        return self._tool_map

    async def call_tool(self, name: str, args: dict[str, Any]) -> Any:
        """Convenience wrapper — invoke a named tool directly."""
        tool = self._tool_map.get(name)
        if tool is None:
            raise ValueError(f"Tool '{name}' not in registry")
        return await tool.ainvoke(args)

    # ── Health ─────────────────────────────────────────────────────────────────

    def get_health(self) -> PoolHealth:
        servers: dict[str, ServerHealth] = {}
        for name in SERVER_NAMES:
            if name in self._server_errors:
                servers[name] = ServerHealth(
                    connected=False,
                    tools=0,
                    error=self._server_errors[name],
                )
            else:
                count = self._server_tool_counts.get(name, 0)
                servers[name] = ServerHealth(
                    connected=count > 0,
                    tools=count,
                )
        return PoolHealth(
            servers=servers,
            total_tools_available=len(self._tools),
            total_tools_expected=EXPECTED_TOOL_COUNT,
        )

    # ── Re-probe ───────────────────────────────────────────────────────────────

    async def re_initialize(self) -> None:
        """Re-probe all MCP servers and update cached health state.

        Call this to refresh connectivity without restarting the hub process —
        useful after starting MCP servers that were down at hub startup.
        """
        logger.info("MCPClientPool: re-probing all MCP servers")
        self._client = None
        self._tools = []
        self._tool_map = {}
        self._server_tool_counts = dict.fromkeys(SERVER_NAMES, 0)
        self._server_errors = {}
        await self.initialize()

    # ── Shutdown ───────────────────────────────────────────────────────────────

    async def shutdown(self) -> None:
        """No persistent connections to close — MultiServerMCPClient is stateless."""
        await asyncio.sleep(0)  # yield to event loop for consistency
        logger.info("MCPClientPool shut down")
