"""Contract tests for Workday MCP server tools."""

from __future__ import annotations

import httpx
import pytest
import respx

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_servers.workday.tools import register_tools
from .conftest import MockContext

BASE_URL = "http://localhost:5003"


@pytest.fixture(scope="module")
def mcp_instance():
    mcp = FastMCP(name="workday-test")
    register_tools(mcp)
    return mcp


@pytest.mark.asyncio
async def test_workday__ping(mcp_instance):
    result = await mcp_instance._tool_manager.call_tool("workday__ping", {"ctx": MockContext()})
    assert result == {"status": "ok", "system": "workday"}


@pytest.mark.asyncio
@respx.mock
async def test_workday__get_employee_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/employees/EMP-001").mock(
        return_value=httpx.Response(200, json={"id": "EMP-001", "name": "Bob"})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "workday__get_employee", {"employee_id": "EMP-001", "ctx": MockContext()}
    )
    assert result["id"] == "EMP-001"


@pytest.mark.asyncio
@respx.mock
async def test_workday__get_employee_404(mcp_instance):
    respx.get(f"{BASE_URL}/api/employees/MISSING").mock(
        return_value=httpx.Response(404, json={"detail": "Not found"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "workday__get_employee", {"employee_id": "MISSING", "ctx": MockContext()}
        )
    assert exc_info.value.code == "404"


@pytest.mark.asyncio
@respx.mock
async def test_workday__list_employees_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/employees").mock(
        return_value=httpx.Response(200, json=[{"id": "EMP-001"}, {"id": "EMP-002"}])
    )
    result = await mcp_instance._tool_manager.call_tool(
        "workday__list_employees", {"ctx": MockContext()}
    )
    assert isinstance(result, list)
    assert len(result) == 2


@pytest.mark.asyncio
@respx.mock
async def test_workday__create_leave_request_success(mcp_instance):
    respx.post(f"{BASE_URL}/api/leave-requests").mock(
        return_value=httpx.Response(
            201, json={"id": "LR-001", "employee_id": "EMP-001", "status": "pending"}
        )
    )
    result = await mcp_instance._tool_manager.call_tool(
        "workday__create_leave_request",
        {
            "employee_id": "EMP-001",
            "start_date": "2026-07-01",
            "end_date": "2026-07-05",
            "ctx": MockContext(),
        },
    )
    assert result["id"] == "LR-001"


@pytest.mark.asyncio
@respx.mock
async def test_workday__update_employee_success(mcp_instance):
    respx.patch(f"{BASE_URL}/api/employees/EMP-001").mock(
        return_value=httpx.Response(200, json={"id": "EMP-001", "department": "Engineering"})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "workday__update_employee",
        {"employee_id": "EMP-001", "department": "Engineering", "ctx": MockContext()},
    )
    assert result["department"] == "Engineering"


@pytest.mark.asyncio
@respx.mock
async def test_workday__get_payroll_summary_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/payroll/EMP-001").mock(
        return_value=httpx.Response(
            200, json={"employee_id": "EMP-001", "gross": 9000.0, "net": 7200.0}
        )
    )
    result = await mcp_instance._tool_manager.call_tool(
        "workday__get_payroll_summary", {"employee_id": "EMP-001", "ctx": MockContext()}
    )
    assert result["employee_id"] == "EMP-001"


@pytest.mark.asyncio
@respx.mock
async def test_workday__get_payroll_summary_500(mcp_instance):
    respx.get(f"{BASE_URL}/api/payroll/ERR").mock(
        return_value=httpx.Response(500, json={"detail": "error"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "workday__get_payroll_summary", {"employee_id": "ERR", "ctx": MockContext()}
        )
    assert exc_info.value.code == "500"
