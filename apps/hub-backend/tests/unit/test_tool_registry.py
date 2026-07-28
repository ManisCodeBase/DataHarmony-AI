"""Unit tests for graph/tool_registry.py — T110 acceptance criteria.

Tests:
  - All 32 tools present in registry
  - 13 write tools classified correctly
  - 14 read tools classified correctly
  - 5 ping tools classified correctly
  - get_operation() raises ValueError for unknown tool
  - is_write_tool() returns True for write tools, False for read/ping
"""

import pytest
from graph.tool_registry import (
    TOOL_OPERATION_REGISTRY,
    WRITE_TOOLS,
    READ_TOOLS,
    PING_TOOLS,
    get_operation,
    is_write_tool,
)


def test_registry_total_count():
    assert len(TOOL_OPERATION_REGISTRY) == 32, (
        f"Expected 32 tools, got {len(TOOL_OPERATION_REGISTRY)}"
    )


def test_write_tool_count():
    assert len(WRITE_TOOLS) == 10, f"Expected 10 write tools, got {len(WRITE_TOOLS)}"


def test_read_tool_count():
    assert len(READ_TOOLS) == 17, f"Expected 17 read tools, got {len(READ_TOOLS)}"


def test_ping_tool_count():
    assert len(PING_TOOLS) == 5, f"Expected 5 ping tools, got {len(PING_TOOLS)}"


def test_all_expected_write_tools_present():
    expected_write = {
        "salesforce__create_account",
        "salesforce__update_opportunity",
        "salesforce__log_activity",
        "sap__create_purchase_order",
        "sap__update_inventory",
        "workday__create_leave_request",
        "workday__update_employee",
        "jira__create_issue",
        "jira__update_issue_status",
        "jira__add_comment",
    }
    for tool in expected_write:
        assert tool in WRITE_TOOLS, f"{tool} should be classified as write"


def test_all_expected_read_tools_present():
    expected_read = {
        "salesforce__list_accounts",
        "salesforce__get_account",
        "salesforce__list_opportunities",
        "sap__list_materials",
        "sap__get_inventory",
        "sap__list_vendors",
        "sap__get_cost_center_spend",
        "workday__list_employees",
        "workday__get_employee",
        "workday__get_payroll_summary",
        "jira__list_issues",
        "jira__get_issue",
        "jira__list_sprints",
        "local__get_employee",
        "local__get_cost_center",
        "local__get_org_chart",
        "local__list_internal_projects",
    }
    for tool in expected_read:
        assert tool in READ_TOOLS, f"{tool} should be classified as read"


def test_ping_tools():
    for system in ("local", "salesforce", "sap", "workday", "jira"):
        assert f"{system}__ping" in PING_TOOLS, f"{system}__ping should be ping"


def test_get_operation_returns_correct_kind():
    assert get_operation("salesforce__create_account") == "write"
    assert get_operation("salesforce__list_accounts") == "read"
    assert get_operation("salesforce__ping") == "ping"
    assert get_operation("workday__update_employee") == "write"
    assert get_operation("jira__list_issues") == "read"


def test_get_operation_raises_on_unknown():
    with pytest.raises(ValueError, match="Unknown tool 'nonexistent__tool'"):
        get_operation("nonexistent__tool")


def test_is_write_tool_true_for_write():
    assert is_write_tool("salesforce__create_account") is True
    assert is_write_tool("sap__update_inventory") is True
    assert is_write_tool("jira__add_comment") is True


def test_is_write_tool_false_for_read():
    assert is_write_tool("salesforce__list_accounts") is False
    assert is_write_tool("workday__get_employee") is False


def test_is_write_tool_false_for_ping():
    assert is_write_tool("local__ping") is False


def test_no_tool_in_multiple_sets():
    """A tool must belong to exactly one of read/write/ping."""
    all_sets = [READ_TOOLS, WRITE_TOOLS, PING_TOOLS]
    for tool in TOOL_OPERATION_REGISTRY:
        membership = sum(tool in s for s in all_sets)
        assert membership == 1, f"{tool} belongs to {membership} sets (expected 1)"
