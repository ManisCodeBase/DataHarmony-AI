"""Contract tests for SAP MCP server tools."""

from __future__ import annotations

import httpx
import pytest
import respx

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_servers.sap.tools import register_tools
from .conftest import MockContext

BASE_URL = "http://localhost:5002"


@pytest.fixture(scope="module")
def mcp_instance():
    mcp = FastMCP(name="sap-test")
    register_tools(mcp)
    return mcp


@pytest.mark.asyncio
async def test_sap__ping(mcp_instance):
    result = await mcp_instance._tool_manager.call_tool("sap__ping", {"ctx": MockContext()})
    assert result == {"status": "ok", "system": "sap"}


@pytest.mark.asyncio
@respx.mock
async def test_sap__get_inventory_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/inventory/ITEM-001").mock(
        return_value=httpx.Response(200, json={"id": "ITEM-001", "qty": 50})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "sap__get_inventory", {"item_id": "ITEM-001", "ctx": MockContext()}
    )
    assert result["id"] == "ITEM-001"


@pytest.mark.asyncio
@respx.mock
async def test_sap__get_inventory_404(mcp_instance):
    respx.get(f"{BASE_URL}/api/inventory/MISSING").mock(
        return_value=httpx.Response(404, json={"detail": "Not found"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "sap__get_inventory", {"item_id": "MISSING", "ctx": MockContext()}
        )
    assert exc_info.value.code == "404"


@pytest.mark.asyncio
@respx.mock
async def test_sap__list_materials_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/materials").mock(
        return_value=httpx.Response(200, json=[{"id": "MAT-001", "name": "Steel"}])
    )
    result = await mcp_instance._tool_manager.call_tool(
        "sap__list_materials", {"ctx": MockContext()}
    )
    assert isinstance(result, list)


@pytest.mark.asyncio
@respx.mock
async def test_sap__create_purchase_order_success(mcp_instance):
    respx.post(f"{BASE_URL}/api/purchase-orders").mock(
        return_value=httpx.Response(
            201, json={"id": "PO-001", "vendor_id": "VEN-001", "status": "pending"}
        )
    )
    result = await mcp_instance._tool_manager.call_tool(
        "sap__create_purchase_order",
        {"vendor_id": "VEN-001", "items": [{"sku": "SKU-1", "qty": 10}], "ctx": MockContext()},
    )
    assert result["id"] == "PO-001"


@pytest.mark.asyncio
@respx.mock
async def test_sap__update_inventory_success(mcp_instance):
    respx.patch(f"{BASE_URL}/api/inventory/ITEM-001").mock(
        return_value=httpx.Response(200, json={"id": "ITEM-001", "quantity": 100})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "sap__update_inventory",
        {"item_id": "ITEM-001", "quantity": 100, "ctx": MockContext()},
    )
    assert result["quantity"] == 100


@pytest.mark.asyncio
@respx.mock
async def test_sap__list_vendors_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/vendors").mock(
        return_value=httpx.Response(200, json=[{"id": "VEN-001", "name": "Acme Supplies"}])
    )
    result = await mcp_instance._tool_manager.call_tool(
        "sap__list_vendors", {"ctx": MockContext()}
    )
    assert isinstance(result, list)


@pytest.mark.asyncio
@respx.mock
async def test_sap__get_cost_center_spend_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/cost-centers/CC-001/spend").mock(
        return_value=httpx.Response(200, json={"cost_center_id": "CC-001", "total_spend": 50000})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "sap__get_cost_center_spend", {"cost_center_id": "CC-001", "ctx": MockContext()}
    )
    assert result["cost_center_id"] == "CC-001"


@pytest.mark.asyncio
@respx.mock
async def test_sap__get_cost_center_spend_500(mcp_instance):
    respx.get(f"{BASE_URL}/api/cost-centers/BAD/spend").mock(
        return_value=httpx.Response(500, json={"detail": "error"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "sap__get_cost_center_spend", {"cost_center_id": "BAD", "ctx": MockContext()}
        )
    assert exc_info.value.code == "500"
