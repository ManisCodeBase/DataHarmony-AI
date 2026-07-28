"""
Tool implementations for the SAP MCP server.

7 tools: 6 CRUD + 1 ping.
Tool naming convention: ``sap__<action>``
"""

from __future__ import annotations

import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from opentelemetry import trace

from .client import api_get, api_post, api_patch
from .settings import Settings

tracer = trace.get_tracer("sap-mcp-server")
settings = Settings()


def _carrier(ctx: Context) -> dict:
    """Extract OTel propagation headers — compatible with FastMCP ≥ 2.x."""
    try:
        rc = ctx.request_context
        if rc and rc.meta:
            return rc.meta.model_dump(exclude_none=True)
    except Exception:
        pass
    return {}


def _raise_tool_error(exc: Exception, tool: str, details: dict) -> None:
    if isinstance(exc, httpx.HTTPStatusError):
        raise ToolError(
            str(exc), code=str(exc.response.status_code), tool=tool, details=details
        ) from exc
    if isinstance(exc, httpx.TimeoutException):
        raise ToolError("Request timed out", code="TIMEOUT", tool=tool, details=details) from exc
    raise ToolError(str(exc), code="INTERNAL", tool=tool, details=details) from exc


def register_tools(mcp: FastMCP) -> None:  # noqa: C901

    @mcp.tool()
    async def sap__get_inventory(item_id: str, ctx: Context) -> dict:
        """Retrieve an inventory item by ID from SAP."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.sap__get_inventory") as span:
            span.set_attribute("mcp.tool.name", "sap__get_inventory")
            span.set_attribute("mcp.item.id", item_id)
            try:
                result = await api_get(
                    settings.api_url, f"/api/inventory/{item_id}", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "sap__get_inventory", {"item_id": item_id})

    @mcp.tool()
    async def sap__list_materials(ctx: Context) -> list:
        """List all SAP materials."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.sap__list_materials") as span:
            span.set_attribute("mcp.tool.name", "sap__list_materials")
            try:
                result = await api_get(
                    settings.api_url, "/api/materials", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "sap__list_materials", {})

    @mcp.tool()
    async def sap__create_purchase_order(
        vendor_id: str, items: list, ctx: Context
    ) -> dict:
        """Create a new SAP purchase order."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.sap__create_purchase_order") as span:
            span.set_attribute("mcp.tool.name", "sap__create_purchase_order")
            span.set_attribute("mcp.vendor.id", vendor_id)
            try:
                result = await api_post(
                    settings.api_url,
                    "/api/purchase-orders",
                    payload={"vendor_id": vendor_id, "items": items},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "sap__create_purchase_order", {"vendor_id": vendor_id})

    @mcp.tool()
    async def sap__update_inventory(item_id: str, quantity: int, ctx: Context) -> dict:
        """Update the quantity of an inventory item in SAP."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.sap__update_inventory") as span:
            span.set_attribute("mcp.tool.name", "sap__update_inventory")
            span.set_attribute("mcp.item.id", item_id)
            try:
                result = await api_patch(
                    settings.api_url,
                    f"/api/inventory/{item_id}",
                    payload={"quantity": quantity},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "sap__update_inventory", {"item_id": item_id})

    @mcp.tool()
    async def sap__list_vendors(ctx: Context) -> list:
        """List all SAP vendors."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.sap__list_vendors") as span:
            span.set_attribute("mcp.tool.name", "sap__list_vendors")
            try:
                result = await api_get(
                    settings.api_url, "/api/vendors", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "sap__list_vendors", {})

    @mcp.tool()
    async def sap__get_cost_center_spend(cost_center_id: str, ctx: Context) -> dict:
        """Retrieve total spend for a SAP cost center."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.sap__get_cost_center_spend") as span:
            span.set_attribute("mcp.tool.name", "sap__get_cost_center_spend")
            span.set_attribute("mcp.cost_center.id", cost_center_id)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/cost-centers/{cost_center_id}/spend",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "sap__get_cost_center_spend", {"cost_center_id": cost_center_id}
                )

    @mcp.tool()
    async def sap__ping(ctx: Context) -> dict:
        """Health check — returns system status."""
        return {"status": "ok", "system": "sap"}
