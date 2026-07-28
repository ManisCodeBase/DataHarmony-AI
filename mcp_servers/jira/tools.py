"""
Tool implementations for the Jira MCP server.

7 tools: 6 CRUD + 1 ping.
Tool naming convention: ``jira__<action>``
"""

from __future__ import annotations

import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from opentelemetry import trace

from .client import api_get, api_post, api_patch
from .settings import Settings

tracer = trace.get_tracer("jira-mcp-server")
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
    async def jira__list_issues(project_key: str, ctx: Context) -> list:
        """List all Jira issues for a project."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.jira__list_issues") as span:
            span.set_attribute("mcp.tool.name", "jira__list_issues")
            span.set_attribute("mcp.project.key", project_key)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/issues?project={project_key}",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "jira__list_issues", {"project_key": project_key})

    @mcp.tool()
    async def jira__get_issue(issue_key: str, ctx: Context) -> dict:
        """Retrieve a single Jira issue by key."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.jira__get_issue") as span:
            span.set_attribute("mcp.tool.name", "jira__get_issue")
            span.set_attribute("mcp.issue.key", issue_key)
            try:
                result = await api_get(
                    settings.api_url, f"/api/issues/{issue_key}", context_carrier=carrier
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "jira__get_issue", {"issue_key": issue_key})

    @mcp.tool()
    async def jira__create_issue(
        project_key: str, summary: str, issue_type: str, ctx: Context
    ) -> dict:
        """Create a new Jira issue."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.jira__create_issue") as span:
            span.set_attribute("mcp.tool.name", "jira__create_issue")
            span.set_attribute("mcp.project.key", project_key)
            try:
                result = await api_post(
                    settings.api_url,
                    "/api/issues",
                    payload={
                        "project_key": project_key,
                        "summary": summary,
                        "issue_type": issue_type,
                    },
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "jira__create_issue", {"project_key": project_key, "summary": summary}
                )

    @mcp.tool()
    async def jira__update_issue_status(issue_key: str, status: str, ctx: Context) -> dict:
        """Update the status of a Jira issue."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.jira__update_issue_status") as span:
            span.set_attribute("mcp.tool.name", "jira__update_issue_status")
            span.set_attribute("mcp.issue.key", issue_key)
            try:
                result = await api_patch(
                    settings.api_url,
                    f"/api/issues/{issue_key}",
                    payload={"status": status},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(
                    exc, "jira__update_issue_status", {"issue_key": issue_key, "status": status}
                )

    @mcp.tool()
    async def jira__list_sprints(board_id: str, ctx: Context) -> list:
        """List all sprints for a Jira board."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.jira__list_sprints") as span:
            span.set_attribute("mcp.tool.name", "jira__list_sprints")
            span.set_attribute("mcp.board.id", board_id)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/boards/{board_id}/sprints",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result.get("items", result) if isinstance(result, dict) else result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "jira__list_sprints", {"board_id": board_id})

    @mcp.tool()
    async def jira__add_comment(issue_key: str, body: str, ctx: Context) -> dict:
        """Add a comment to a Jira issue."""
        carrier: dict = _carrier(ctx)
        with tracer.start_as_current_span("mcp.tool.jira__add_comment") as span:
            span.set_attribute("mcp.tool.name", "jira__add_comment")
            span.set_attribute("mcp.issue.key", issue_key)
            try:
                result = await api_post(
                    settings.api_url,
                    f"/api/issues/{issue_key}/comments",
                    payload={"body": body},
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                _raise_tool_error(exc, "jira__add_comment", {"issue_key": issue_key})

    @mcp.tool()
    async def jira__ping(ctx: Context) -> dict:
        """Health check — returns system status."""
        return {"status": "ok", "system": "jira"}
