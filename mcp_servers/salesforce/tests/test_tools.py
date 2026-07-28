"""Contract tests for Salesforce MCP server tools."""

from __future__ import annotations

import httpx
import pytest
import respx

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_servers.salesforce.tools import register_tools
from .conftest import MockContext

BASE_URL = "http://localhost:5001"


@pytest.fixture(scope="module")
def mcp_instance():
    mcp = FastMCP(name="salesforce-test")
    register_tools(mcp)
    return mcp


# ---------------------------------------------------------------------------
# salesforce__ping
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_salesforce__ping(mcp_instance):
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool("salesforce__ping", {"ctx": ctx})
    assert result == {"status": "ok", "system": "salesforce"}


# ---------------------------------------------------------------------------
# salesforce__list_accounts
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_salesforce__list_accounts_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/accounts").mock(
        return_value=httpx.Response(200, json=[{"id": "ACC-001", "name": "Acme"}])
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "salesforce__list_accounts", {"ctx": ctx}
    )
    assert isinstance(result, list)
    assert result[0]["id"] == "ACC-001"


# ---------------------------------------------------------------------------
# salesforce__get_account
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_salesforce__get_account_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/accounts/ACC-001").mock(
        return_value=httpx.Response(200, json={"id": "ACC-001", "name": "Acme"})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "salesforce__get_account", {"account_id": "ACC-001", "ctx": ctx}
    )
    assert result["id"] == "ACC-001"


@pytest.mark.asyncio
@respx.mock
async def test_salesforce__get_account_404(mcp_instance):
    respx.get(f"{BASE_URL}/api/accounts/MISSING").mock(
        return_value=httpx.Response(404, json={"detail": "Not found"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "salesforce__get_account", {"account_id": "MISSING", "ctx": MockContext()}
        )
    assert exc_info.value.code == "404"


# ---------------------------------------------------------------------------
# salesforce__create_account
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_salesforce__create_account_success(mcp_instance):
    respx.post(f"{BASE_URL}/api/accounts").mock(
        return_value=httpx.Response(201, json={"id": "ACC-NEW", "name": "NewCo"})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "salesforce__create_account",
        {"name": "NewCo", "industry": "Tech", "ctx": ctx},
    )
    assert result["id"] == "ACC-NEW"


# ---------------------------------------------------------------------------
# salesforce__update_opportunity
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_salesforce__update_opportunity_success(mcp_instance):
    respx.patch(f"{BASE_URL}/api/opportunities/OPP-001").mock(
        return_value=httpx.Response(200, json={"id": "OPP-001", "stage": "Closed Won"})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "salesforce__update_opportunity",
        {"opp_id": "OPP-001", "stage": "Closed Won", "ctx": ctx},
    )
    assert result["stage"] == "Closed Won"


# ---------------------------------------------------------------------------
# salesforce__list_opportunities
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_salesforce__list_opportunities_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/opportunities").mock(
        return_value=httpx.Response(200, json=[{"id": "OPP-001"}])
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "salesforce__list_opportunities", {"ctx": ctx}
    )
    assert isinstance(result, list)


# ---------------------------------------------------------------------------
# salesforce__log_activity
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@respx.mock
async def test_salesforce__log_activity_success(mcp_instance):
    respx.post(f"{BASE_URL}/api/activities").mock(
        return_value=httpx.Response(201, json={"id": "ACT-001", "account_id": "ACC-001"})
    )
    ctx = MockContext()
    result = await mcp_instance._tool_manager.call_tool(
        "salesforce__log_activity",
        {"account_id": "ACC-001", "activity_type": "call", "notes": "Follow-up", "ctx": ctx},
    )
    assert result["id"] == "ACT-001"


@pytest.mark.asyncio
@respx.mock
async def test_salesforce__log_activity_500(mcp_instance):
    respx.post(f"{BASE_URL}/api/activities").mock(
        return_value=httpx.Response(500, json={"detail": "Server error"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "salesforce__log_activity",
            {
                "account_id": "ACC-001",
                "activity_type": "call",
                "notes": "note",
                "ctx": MockContext(),
            },
        )
    assert exc_info.value.code == "500"
