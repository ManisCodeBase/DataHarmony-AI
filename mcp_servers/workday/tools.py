"""
Tool implementations for the Workday MCP server.

6 tools: 5 CRUD + 1 ping.
Tool naming convention: ``workday__<action>``
"""

from __future__ import annotations

import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from opentelemetry import trace

from .client import api_get, api_post, api_patch
from .settings import Settings

tracer = trace.get_tracer("workday-mcp-server")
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
    async def workday__get_employee(employee_id: str, ctx: Context) -> dict:
        """Retrieve a Workday employee record by ID."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.workday__get_employee") as span:
            span.set_attribute("mcp.tool.name", "workday__get_employee")
            span.set_attribute("mcp.employee.id", employee_id)
            try:
                result = await api_get(
                    settings.api_url, f"/api/employees/{employee_id}", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "workday__get_employee", {"employee_id": employee_id})

    @mcp.tool()
    async def workday__list_employees(ctx: Context) -> list:
        """List all Workday employees."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.workday__list_employees") as span:
            span.set_attribute("mcp.tool.name", "workday__list_employees")
            try:
                result = await api_get(
                    settings.api_url, "/api/employees", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "workday__list_employees", {})

    @mcp.tool()
    async def workday__create_leave_request(
        employee_id: str, start_date: str, end_date: str, ctx: Context
    ) -> dict:
        """Create a leave request for a Workday employee."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.workday__create_leave_request") as span:
            span.set_attribute("mcp.tool.name", "workday__create_leave_request")
            span.set_attribute("mcp.employee.id", employee_id)
            try:
                result = await api_post(
                    settings.api_url,
                    "/api/leave-requests",
                    payload={
                        "employee_id": employee_id,
                        "start_date": start_date,
                        "end_date": end_date,
                    },
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "workday__create_leave_request", {"employee_id": employee_id}
                )

    @mcp.tool()
    async def workday__update_employee(
        employee_id: str, department: str, ctx: Context
    ) -> dict:
        """Update an employee's department in Workday."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.workday__update_employee") as span:
            span.set_attribute("mcp.tool.name", "workday__update_employee")
            span.set_attribute("mcp.employee.id", employee_id)
            try:
                result = await api_patch(
                    settings.api_url,
                    f"/api/employees/{employee_id}",
                    payload={"department": department},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "workday__update_employee", {"employee_id": employee_id}
                )

    @mcp.tool()
    async def workday__get_payroll_summary(employee_id: str, ctx: Context) -> dict:
        """Retrieve the payroll summary for a Workday employee."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.workday__get_payroll_summary") as span:
            span.set_attribute("mcp.tool.name", "workday__get_payroll_summary")
            span.set_attribute("mcp.employee.id", employee_id)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/payroll/{employee_id}",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "workday__get_payroll_summary", {"employee_id": employee_id}
                )

    @mcp.tool()
    async def workday__ping(ctx: Context) -> dict:
        """Health check — returns system status."""
        return {"status": "ok", "system": "workday"}
