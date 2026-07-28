"""Shared test fixtures for hub-backend tests."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from mcp_clients.types import PoolHealth, ServerHealth
from langchain_core.tools import BaseTool, tool as lc_tool


def _make_mock_tool(name: str, description: str = "") -> BaseTool:
    @lc_tool
    def _t() -> dict:
        """Placeholder."""
        return {}

    _t.name = name
    _t.description = description or name
    return _t


@pytest.fixture
def mock_pool():
    """A minimal MCPClientPool mock with all 5 servers healthy."""
    pool = MagicMock()
    pool.get_health.return_value = PoolHealth(
        servers={
            "local": ServerHealth(connected=True, tools=5),
            "salesforce": ServerHealth(connected=True, tools=7),
            "sap": ServerHealth(connected=True, tools=7),
            "workday": ServerHealth(connected=True, tools=6),
            "jira": ServerHealth(connected=True, tools=7),
        },
        total_tools_available=32,
    )
    pool.call_tool = AsyncMock(return_value={"items": []})

    mock_tools = [
        _make_mock_tool("salesforce__list_accounts", "List Salesforce accounts"),
        _make_mock_tool("jira__list_issues", "List Jira issues"),
    ]
    pool.get_tools.return_value = mock_tools
    pool.get_tool_map.return_value = {t.name: t for t in mock_tools}
    return pool


@pytest.fixture
def mock_llm():
    """Mock LLM that returns a simple JSON classification."""
    llm = MagicMock()

    async def fake_invoke(messages):
        msg = MagicMock()
        msg.content = '{"intent": "read_report", "reasoning": "user wants data"}'
        msg.tool_calls = []
        return msg

    llm.ainvoke = fake_invoke
    llm.bind_tools = MagicMock(return_value=llm)
    return llm
