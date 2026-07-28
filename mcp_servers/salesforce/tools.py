"""
Tool implementations for the Salesforce MCP server.

7 tools: 6 CRUD + 1 ping.
Tool naming convention: ``salesforce__<action>``
"""

from __future__ import annotations

import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from opentelemetry import trace

from .client import api_get, api_post, api_patch
from .settings import Settings

tracer = trace.get_tracer("salesforce-mcp-server")
settings = Settings()


def _carrier(ctx: Context) -> dict:
    """Extract OTel propagation headers from the MCP request context.

    FastMCP ≥ 2.x moved meta from Context.meta to Context.request_context.meta
    (a Pydantic model). This helper safely reads it in both old and new versions.
    """
    try:
        rc = ctx.request_context
        if rc and rc.meta:
            return rc.meta.model_dump(exclude_none=True)
    except Exception:
        pass
    return {}


def _raise_tool_error(exc: Exception, tool: str, details: dict) -> None:
    """Normalise httpx errors → structured ToolError."""
    if isinstance(exc, httpx.HTTPStatusError):
        raise ToolError(
            str(exc),
            code=str(exc.response.status_code),
            tool=tool,
            details=details,
        ) from exc
    if isinstance(exc, httpx.TimeoutException):
        raise ToolError(
            "Request timed out",
            code="TIMEOUT",
            tool=tool,
            details=details,
        ) from exc
    raise ToolError(str(exc), code="INTERNAL", tool=tool, details=details) from exc


def register_tools(mcp: FastMCP) -> None:  # noqa: C901

    @mcp.tool()
    async def salesforce__list_accounts(ctx: Context) -> list:
        """List all Salesforce accounts."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.salesforce__list_accounts") as span:
            span.set_attribute("mcp.tool.name", "salesforce__list_accounts")
            try:
                result = await api_get(settings.api_url, "/api/accounts", context_carrier=carrier)
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "salesforce__list_accounts", {})

    @mcp.tool()
    async def salesforce__get_account(account_id: str, ctx: Context) -> dict:
        """Retrieve a Salesforce account by ID."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.salesforce__get_account") as span:
            span.set_attribute("mcp.tool.name", "salesforce__get_account")
            span.set_attribute("mcp.account.id", account_id)
            try:
                result = await api_get(
                    settings.api_url, f"/api/accounts/{account_id}", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "salesforce__get_account", {"account_id": account_id})

    @mcp.tool()
    async def salesforce__create_account(name: str, industry: str, ctx: Context) -> dict:
        """Create a new Salesforce account."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.salesforce__create_account") as span:
            span.set_attribute("mcp.tool.name", "salesforce__create_account")
            try:
                result = await api_post(
                    settings.api_url,
                    "/api/accounts",
                    payload={"name": name, "industry": industry},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "salesforce__create_account", {"name": name})

    @mcp.tool()
    async def salesforce__update_opportunity(opp_id: str, stage: str, ctx: Context) -> dict:
        """Update the stage of a Salesforce opportunity."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.salesforce__update_opportunity") as span:
            span.set_attribute("mcp.tool.name", "salesforce__update_opportunity")
            span.set_attribute("mcp.opportunity.id", opp_id)
            try:
                result = await api_patch(
                    settings.api_url,
                    f"/api/opportunities/{opp_id}",
                    payload={"stage": stage},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "salesforce__update_opportunity", {"opp_id": opp_id})

    @mcp.tool()
    async def salesforce__list_opportunities(ctx: Context) -> list:
        """List all Salesforce opportunities."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.salesforce__list_opportunities") as span:
            span.set_attribute("mcp.tool.name", "salesforce__list_opportunities")
            try:
                result = await api_get(
                    settings.api_url, "/api/opportunities", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "salesforce__list_opportunities", {})

    @mcp.tool()
    async def salesforce__log_activity(
        account_id: str, activity_type: str, notes: str, ctx: Context
    ) -> dict:
        """Log a CRM activity against a Salesforce account."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.salesforce__log_activity") as span:
            span.set_attribute("mcp.tool.name", "salesforce__log_activity")
            span.set_attribute("mcp.account.id", account_id)
            try:
                result = await api_post(
                    settings.api_url,
                    "/api/activities",
                    payload={
                        "account_id": account_id,
                        "activity_type": activity_type,
                        "notes": notes,
                    },
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "salesforce__log_activity", {"account_id": account_id}
                )

    @mcp.tool()
    async def salesforce__ping(ctx: Context) -> dict:
        """Health check — returns system status."""
        return {"status": "ok", "system": "salesforce"}
