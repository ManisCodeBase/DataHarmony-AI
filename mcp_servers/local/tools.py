"""
Tool implementations for the Local MCP server.

Exposes 5 tools (4 read-only + 1 ping) that proxy requests to the
company-backend FastAPI service.

Tool naming convention: ``local__<action>``
"""

from __future__ import annotations

import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from opentelemetry import trace

from .client import api_get
from .settings import Settings

tracer = trace.get_tracer("local-mcp-server")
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


def register_tools(mcp: FastMCP) -> None:  # noqa: C901

    @mcp.tool()
    async def local__get_employee(employee_id: str, ctx: Context) -> dict:
        """Retrieve a company employee record by ID."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.local__get_employee") as span:
            span.set_attribute("mcp.tool.name", "local__get_employee")
            span.set_attribute("mcp.employee.id", employee_id)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/employees/{employee_id}",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except httpx.HTTPStatusError as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code=str(exc.response.status_code),
                    tool="local__get_employee",
                    details={"employee_id": employee_id},
                ) from exc
            except httpx.TimeoutException as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    "Request timed out",
                    code="TIMEOUT",
                    tool="local__get_employee",
                    details={"employee_id": employee_id},
                ) from exc
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code="INTERNAL",
                    tool="local__get_employee",
                    details={},
                ) from exc

    @mcp.tool()
    async def local__get_cost_center(cost_center_id: str, ctx: Context) -> dict:
        """Retrieve a cost center record by ID."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.local__get_cost_center") as span:
            span.set_attribute("mcp.tool.name", "local__get_cost_center")
            span.set_attribute("mcp.cost_center.id", cost_center_id)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/cost-centers/{cost_center_id}",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except httpx.HTTPStatusError as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code=str(exc.response.status_code),
                    tool="local__get_cost_center",
                    details={"cost_center_id": cost_center_id},
                ) from exc
            except httpx.TimeoutException as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    "Request timed out",
                    code="TIMEOUT",
                    tool="local__get_cost_center",
                    details={"cost_center_id": cost_center_id},
                ) from exc
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code="INTERNAL",
                    tool="local__get_cost_center",
                    details={},
                ) from exc

    @mcp.tool()
    async def local__get_org_chart(ctx: Context) -> dict:
        """Retrieve the full company organisational chart."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.local__get_org_chart") as span:
            span.set_attribute("mcp.tool.name", "local__get_org_chart")
            try:
                result = await api_get(
                    settings.api_url,
                    "/api/org-chart",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except httpx.HTTPStatusError as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code=str(exc.response.status_code),
                    tool="local__get_org_chart",
                    details={},
                ) from exc
            except httpx.TimeoutException as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    "Request timed out",
                    code="TIMEOUT",
                    tool="local__get_org_chart",
                    details={},
                ) from exc
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code="INTERNAL",
                    tool="local__get_org_chart",
                    details={},
                ) from exc

    @mcp.tool()
    async def local__list_internal_projects(ctx: Context) -> list:
        """List all internal company projects."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.local__list_internal_projects") as span:
            span.set_attribute("mcp.tool.name", "local__list_internal_projects")
            try:
                result = await api_get(
                    settings.api_url,
                    "/api/projects",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except httpx.HTTPStatusError as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code=str(exc.response.status_code),
                    tool="local__list_internal_projects",
                    details={},
                ) from exc
            except httpx.TimeoutException as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    "Request timed out",
                    code="TIMEOUT",
                    tool="local__list_internal_projects",
                    details={},
                ) from exc
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    str(exc),
                    code="INTERNAL",
                    tool="local__list_internal_projects",
                    details={},
                ) from exc

    @mcp.tool()
    async def local__ping(ctx: Context) -> dict:
        """Health check — returns system status."""
        return {"status": "ok", "system": "local"}
