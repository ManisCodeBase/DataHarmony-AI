"""Contract tests for Jira MCP server tools."""

from __future__ import annotations

import httpx
import pytest
import respx

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_servers.jira.tools import register_tools
from .conftest import MockContext

BASE_URL = "http://localhost:5004"


@pytest.fixture(scope="module")
def mcp_instance():
    mcp = FastMCP(name="jira-test")
    register_tools(mcp)
    return mcp


@pytest.mark.asyncio
async def test_jira__ping(mcp_instance):
    result = await mcp_instance._tool_manager.call_tool("jira__ping", {"ctx": MockContext()})
    assert result == {"status": "ok", "system": "jira"}


@pytest.mark.asyncio
@respx.mock
async def test_jira__list_issues_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/issues?project=PROJ-1").mock(
        return_value=httpx.Response(200, json=[{"key": "PROJ-1-1", "summary": "Bug"}])
    )
    result = await mcp_instance._tool_manager.call_tool(
        "jira__list_issues", {"project_key": "PROJ-1", "ctx": MockContext()}
    )
    assert isinstance(result, list)
    assert result[0]["key"] == "PROJ-1-1"


@pytest.mark.asyncio
@respx.mock
async def test_jira__get_issue_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/issues/PROJ-1-1").mock(
        return_value=httpx.Response(200, json={"key": "PROJ-1-1", "status": "Open"})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "jira__get_issue", {"issue_key": "PROJ-1-1", "ctx": MockContext()}
    )
    assert result["key"] == "PROJ-1-1"


@pytest.mark.asyncio
@respx.mock
async def test_jira__get_issue_404(mcp_instance):
    respx.get(f"{BASE_URL}/api/issues/MISSING-1").mock(
        return_value=httpx.Response(404, json={"detail": "Not found"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "jira__get_issue", {"issue_key": "MISSING-1", "ctx": MockContext()}
        )
    assert exc_info.value.code == "404"


@pytest.mark.asyncio
@respx.mock
async def test_jira__create_issue_success(mcp_instance):
    respx.post(f"{BASE_URL}/api/issues").mock(
        return_value=httpx.Response(
            201, json={"key": "PROJ-1-2", "summary": "New feature", "status": "Open"}
        )
    )
    result = await mcp_instance._tool_manager.call_tool(
        "jira__create_issue",
        {
            "project_key": "PROJ-1",
            "summary": "New feature",
            "issue_type": "Story",
            "ctx": MockContext(),
        },
    )
    assert result["key"] == "PROJ-1-2"


@pytest.mark.asyncio
@respx.mock
async def test_jira__update_issue_status_success(mcp_instance):
    respx.patch(f"{BASE_URL}/api/issues/PROJ-1-1").mock(
        return_value=httpx.Response(200, json={"key": "PROJ-1-1", "status": "In Progress"})
    )
    result = await mcp_instance._tool_manager.call_tool(
        "jira__update_issue_status",
        {"issue_key": "PROJ-1-1", "status": "In Progress", "ctx": MockContext()},
    )
    assert result["status"] == "In Progress"


@pytest.mark.asyncio
@respx.mock
async def test_jira__list_sprints_success(mcp_instance):
    respx.get(f"{BASE_URL}/api/boards/BOARD-1/sprints").mock(
        return_value=httpx.Response(200, json=[{"id": "SP-1", "name": "Sprint 1"}])
    )
    result = await mcp_instance._tool_manager.call_tool(
        "jira__list_sprints", {"board_id": "BOARD-1", "ctx": MockContext()}
    )
    assert isinstance(result, list)


@pytest.mark.asyncio
@respx.mock
async def test_jira__add_comment_success(mcp_instance):
    respx.post(f"{BASE_URL}/api/issues/PROJ-1-1/comments").mock(
        return_value=httpx.Response(
            201, json={"id": "CMT-001", "issue_key": "PROJ-1-1", "body": "Looks good!"}
        )
    )
    result = await mcp_instance._tool_manager.call_tool(
        "jira__add_comment",
        {"issue_key": "PROJ-1-1", "body": "Looks good!", "ctx": MockContext()},
    )
    assert result["id"] == "CMT-001"


@pytest.mark.asyncio
@respx.mock
async def test_jira__add_comment_500(mcp_instance):
    respx.post(f"{BASE_URL}/api/issues/PROJ-1-1/comments").mock(
        return_value=httpx.Response(500, json={"detail": "error"})
    )
    with pytest.raises(ToolError) as exc_info:
        await mcp_instance._tool_manager.call_tool(
            "jira__add_comment",
            {"issue_key": "PROJ-1-1", "body": "bad", "ctx": MockContext()},
        )
    assert exc_info.value.code == "500"
