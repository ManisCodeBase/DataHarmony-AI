"""Contract tests for Local MCP server tools (httpx mocked via respx)."""

from __future__ import annotations

import httpx
import pytest
import respx

from mcp_servers.local.tools import register_tools
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from .conftest import MockContext

BASE_URL = "http://localhost:8000"

# ---------------------------------------------------------------------------
# Helpers — build the tool functions from a live FastMCP instance
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def mcp_instance():
    mcp = FastMCP(name="local-test")
    register_tools(mcp)
    return mcp


# ---------------------------------------------------------------------------
# local__ping
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_local__ping_returns_ok(mcp_instance):
    ctx = MockContext()
    # Directly call the registered tool function
    result = await mcp_instance._tool_manager.call_tool("local__ping", {"ctx": ctx})
    assert result["status"] == "ok"
    assert result["system"] == "local"


# ---------------------------------------------------------------------------
# local__get_employee
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_local__get_employee_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/employees/EMP-001").mock(
        return_value=httpx.Response(200, json={"id": "EMP-001", "name": "Alice"})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "local__get_employee", {"employee_id": "EMP-001", "ctx": ctx}
    )
    assert result["id"] == "EMP-001"


@pytest.mark.asyncio
@respx.mock
async def test_local__get_employee_404(mcp_instance):
    respx.get(f"{BASE_URL}/api/employees/BAD").mock(
        return_value=httpx.Response(404, json={"detail": "Not found"})
    )
    ctx = MockContext()
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "local__get_employee", {"employee_id": "BAD", "ctx": ctx}
        )
    assert exc_info.value.code == "404"


# ---------------------------------------------------------------------------
# local__get_cost_center
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_local__get_cost_center_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/cost-centers/CC-001").mock(
        return_value=httpx.Response(200, json={"id": "CC-001", "name": "Engineering"})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "local__get_cost_center", {"cost_center_id": "CC-001", "ctx": ctx}
    )
    assert result["id"] == "CC-001"


# ---------------------------------------------------------------------------
# local__get_org_chart
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_local__get_org_chart_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/org-chart").mock(
        return_value=httpx.Response(200, json={"departments": []})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "local__get_org_chart", {"ctx": ctx}
    )
    assert "departments" in result


# ---------------------------------------------------------------------------
# local__list_internal_projects
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_local__list_internal_projects_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/projects").mock(
        return_value=httpx.Response(200, json=[{"id": "PROJ-1", "name": "Alpha"}])
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "local__list_internal_projects", {"ctx": ctx}
    )
    assert isinstance(result, list)
    assert result[0]["id"] == "PROJ-1"


@pytest.mark.asyncio
@respx.mock
async def test_local__list_internal_projects_500(mcp_instance):
    respx.get(f"{BASE_URL}/api/projects").mock(
        return_value=httpx.Response(500, json={"detail": "Internal Server Error"})
    )
    ctx = MockContext()
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "local__list_internal_projects", {"ctx": ctx}
        )
    assert exc_info.value.code == "500"
