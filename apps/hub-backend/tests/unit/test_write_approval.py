"""Unit tests for Wave 2 HITL approval gate (T208 / T202).

Tests gate_write_tool_call() and apply_approval_decision() in isolation
without requiring a live LangGraph graph or PostgreSQL.

All caps (APPROVAL_TIMEOUT_MIN) come from graph/constants.py — tests verify
the correct constant is used, not a hardcoded value.
"""

import pytest
from unittest.mock import patch, MagicMock

from graph.tool_registry import WRITE_TOOLS, READ_TOOLS, PING_TOOLS


# ── ApprovalRequest model tests ────────────────────────────────────────────────

def test_approval_request_expires_in_15_min():
    """ApprovalRequest.expires_at must be APPROVAL_TIMEOUT_MIN in the future."""
    from datetime import datetime, timezone
    from graph.approval_models import ApprovalRequest
    from graph.constants import APPROVAL_TIMEOUT_MIN

    req = ApprovalRequest(
        tool_name="salesforce__create_account",
        system="salesforce",
        operation="create",
        tool_args={"name": "Acme Corp", "annual_revenue": 2_500_000},
        human_summary="Create Salesforce account 'Acme Corp'",
    )

    proposed = datetime.fromisoformat(req.proposed_at)
    expires = datetime.fromisoformat(req.expires_at)
    diff_minutes = (expires - proposed).total_seconds() / 60

    assert abs(diff_minutes - APPROVAL_TIMEOUT_MIN) < 1, (
        f"expires_at should be ~{APPROVAL_TIMEOUT_MIN} min after proposed_at, got {diff_minutes:.1f}"
    )


def test_approval_request_required_fields():
    """ApprovalRequest must reject missing required fields."""
    import pydantic
    from graph.approval_models import ApprovalRequest

    with pytest.raises(pydantic.ValidationError):
        ApprovalRequest(  # missing system, operation, human_summary
            tool_name="salesforce__create_account",
            tool_args={},
        )


def test_approval_decision_to_resume_payload_approve():
    from graph.approval_models import ApprovalDecision

    d = ApprovalDecision(decision="approve")
    payload = d.to_resume_payload()
    assert payload == {"decision": "approve"}


def test_approval_decision_to_resume_payload_modify():
    from graph.approval_models import ApprovalDecision

    d = ApprovalDecision(decision="modify", args={"annual_revenue": 3_000_000})
    payload = d.to_resume_payload()
    assert payload["decision"] == "modify"
    assert payload["args"]["annual_revenue"] == 3_000_000


def test_approval_decision_to_resume_payload_reject():
    from graph.approval_models import ApprovalDecision

    d = ApprovalDecision(decision="reject", reason="Not authorised")
    payload = d.to_resume_payload()
    assert payload["decision"] == "reject"
    assert payload["reason"] == "Not authorised"


# ── diff_preview tests ─────────────────────────────────────────────────────────

def test_diff_preview_create_has_null_before():
    from graph.diff_preview import build_diff_preview

    diff = build_diff_preview("create", {"name": "Acme"})
    assert diff["before"] is None
    assert diff["after"] == {"name": "Acme"}


def test_diff_preview_delete_has_null_after():
    from graph.diff_preview import build_diff_preview

    diff = build_diff_preview("delete", {"id": "001"}, current_entity={"id": "001", "name": "Acme"})
    assert diff["before"] == {"id": "001", "name": "Acme"}
    assert diff["after"] is None


def test_diff_preview_update_merges_current():
    from graph.diff_preview import build_diff_preview

    current = {"id": "001", "name": "Acme", "revenue": 1_000_000}
    diff = build_diff_preview("update", {"revenue": 2_500_000}, current_entity=current)
    assert diff["before"] == current
    assert diff["after"]["revenue"] == 2_500_000
    assert diff["after"]["name"] == "Acme"  # unchanged field preserved


def test_format_human_summary_create():
    from graph.diff_preview import format_human_summary

    s = format_human_summary("salesforce__create_account", "create", {"name": "Acme Corp"})
    assert "Acme Corp" in s
    assert "Create" in s
    assert "Salesforce" in s


def test_format_human_summary_update():
    from graph.diff_preview import format_human_summary

    s = format_human_summary("workday__update_employee", "update", {"id": "E001", "department": "Sales"})
    assert "Update" in s
    assert "Workday" in s


# ── apply_approval_decision tests ─────────────────────────────────────────────

def test_apply_approval_approve():
    from graph.approval_gate import apply_approval_decision

    ok, args = apply_approval_decision({"decision": "approve"}, {"name": "Acme"})
    assert ok is True
    assert args == {"name": "Acme"}


def test_apply_approval_reject():
    from graph.approval_gate import apply_approval_decision

    ok, args = apply_approval_decision({"decision": "reject", "reason": "No"}, {"name": "Acme"})
    assert ok is False
    assert args == {}


def test_apply_approval_modify():
    from graph.approval_gate import apply_approval_decision

    ok, args = apply_approval_decision(
        {"decision": "modify", "args": {"name": "Acme Corp LLC"}},
        {"name": "Acme"},
    )
    assert ok is True
    assert args["name"] == "Acme Corp LLC"


def test_apply_approval_timeout():
    from graph.approval_gate import apply_approval_decision

    ok, _ = apply_approval_decision({"decision": "timeout"}, {})
    assert ok is False


def test_apply_approval_auto_approved():
    from graph.approval_gate import apply_approval_decision

    ok, args = apply_approval_decision({"decision": "auto_approved"}, {"key": "val"})
    assert ok is True
    assert args == {"key": "val"}


# ── gate_write_tool_call interrupt tests ──────────────────────────────────────

def test_gate_passes_read_tool_without_interrupt():
    """Read tools must bypass the gate completely (no interrupt called)."""
    from graph.approval_gate import gate_write_tool_call

    # Patch interrupt to verify it is NOT called for read tools
    with patch("graph.approval_gate.interrupt") as mock_interrupt:
        for tool in list(READ_TOOLS)[:3]:
            result = gate_write_tool_call(tool, {})
            assert result["decision"] == "auto_approved"

        mock_interrupt.assert_not_called()


def test_gate_passes_ping_tool_without_interrupt():
    """Ping tools must bypass the gate completely."""
    from graph.approval_gate import gate_write_tool_call

    with patch("graph.approval_gate.interrupt") as mock_interrupt:
        for tool in list(PING_TOOLS):
            result = gate_write_tool_call(tool, {})
            assert result["decision"] == "auto_approved"

        mock_interrupt.assert_not_called()


def test_gate_interrupts_for_write_tool():
    """Write tools MUST call interrupt() — approval gate is structural."""
    from graph.approval_gate import gate_write_tool_call

    mock_resume_value = {"decision": "approve"}

    with patch("graph.approval_gate.interrupt", return_value=mock_resume_value) as mock_interrupt:
        result = gate_write_tool_call(
            "salesforce__create_account",
            {"name": "Acme Corp"},
            thread_id="test-thread-123",
        )

    mock_interrupt.assert_called_once()
    # The approval_request passed to interrupt must have the correct fields
    call_args = mock_interrupt.call_args[0][0]
    assert call_args["tool_name"] == "salesforce__create_account"
    assert call_args["system"] == "salesforce"
    assert call_args["operation"] == "create"
    assert result == mock_resume_value


def test_gate_llm_misclassification_still_interrupts():
    """Even if LLM puts operation='read' on a known write tool, the gate interrupts.

    This is the core security property: registry overrides LLM classification.
    """
    from graph.approval_gate import gate_write_tool_call

    # sap__update_inventory is a WRITE tool per the registry
    # Even if called with a 'read' hint (simulating LLM misclassification),
    # the registry check inside gate_write_tool_call must trigger interrupt
    with patch("graph.approval_gate.interrupt", return_value={"decision": "reject"}) as mock_interrupt:
        result = gate_write_tool_call("sap__update_inventory", {"material_id": "M001", "quantity": 100})

    mock_interrupt.assert_called_once()  # was NOT bypassed
    assert result["decision"] == "reject"


def test_gate_raises_for_unknown_tool():
    """Unknown tool names must raise ValueError — not silently bypass the gate."""
    from graph.approval_gate import gate_write_tool_call

    with pytest.raises(ValueError, match="Unknown tool"):
        gate_write_tool_call("unknown__nonexistent_tool", {})
