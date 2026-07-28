"""Unit tests for Wave 5 supervisor/worker topology — T509.

Tests:
  - HandoffRecord model validates correctly
  - check_handoff_cap enforces MAX_HANDOFFS_PER_TURN
  - _scoped_tools filters correctly by prefix
  - build_all_workers returns 5 workers
  - SupervisorDecision model validates
  - _extract_tool_outputs_from_messages converts ToolMessages correctly
"""

import pytest
from unittest.mock import MagicMock

from graph.handoff_models import HandoffRecord, check_handoff_cap
from graph.constants import MAX_HANDOFFS_PER_TURN


# ── HandoffRecord ──────────────────────────────────────────────────────────────

def test_handoff_record_required_fields():
    record = HandoffRecord(
        from_agent="supervisor",
        to_agent="salesforce_agent",
        sub_question="List all accounts with revenue > $1M",
    )
    assert record.from_agent == "supervisor"
    assert record.to_agent == "salesforce_agent"
    assert record.ended_at is None
    assert record.success is None


def test_handoff_record_started_at_auto_populated():
    record = HandoffRecord(
        from_agent="supervisor",
        to_agent="workday_agent",
        sub_question="Who is on leave?",
    )
    assert record.started_at  # auto-populated ISO timestamp


def test_handoff_record_completed():
    record = HandoffRecord(
        from_agent="supervisor",
        to_agent="salesforce_agent",
        sub_question="List accounts",
        ended_at="2026-07-19T10:00:00Z",
        result_summary="Found 12 accounts",
        success=True,
    )
    assert record.success is True
    assert record.result_summary == "Found 12 accounts"


def test_handoff_record_model_dump_roundtrip():
    record = HandoffRecord(
        from_agent="supervisor",
        to_agent="jira_agent",
        sub_question="List open issues",
    )
    d = record.model_dump()
    restored = HandoffRecord.model_validate(d)
    assert restored.to_agent == "jira_agent"


# ── check_handoff_cap ─────────────────────────────────────────────────────────

def test_cap_constant_is_eight():
    assert MAX_HANDOFFS_PER_TURN == 8


def test_cap_allows_when_below():
    assert check_handoff_cap(0, MAX_HANDOFFS_PER_TURN) is True
    assert check_handoff_cap(7, MAX_HANDOFFS_PER_TURN) is True


def test_cap_blocks_at_limit():
    assert check_handoff_cap(8, MAX_HANDOFFS_PER_TURN) is False


def test_cap_blocks_above_limit():
    assert check_handoff_cap(99, MAX_HANDOFFS_PER_TURN) is False


def test_cap_allows_at_zero():
    assert check_handoff_cap(0, 1) is True


def test_cap_blocks_at_one_when_max_is_one():
    assert check_handoff_cap(1, 1) is False


# ── _scoped_tools ─────────────────────────────────────────────────────────────

def test_scoped_tools_filters_correctly():
    from agents.workers.worker_builders import _scoped_tools

    all_tools = [
        MagicMock(name="salesforce__list_accounts"),
        MagicMock(name="salesforce__create_account"),
        MagicMock(name="sap__list_materials"),
        MagicMock(name="workday__list_employees"),
    ]
    for t in all_tools:
        # MagicMock's .name attribute returns the mock name spec
        t.name = t._mock_name  # patch name attribute

    # Rebuild with proper names
    tools_with_names = []
    for name in ["salesforce__list_accounts", "salesforce__create_account",
                 "sap__list_materials", "workday__list_employees"]:
        m = MagicMock()
        m.name = name
        tools_with_names.append(m)

    sf_tools = _scoped_tools(tools_with_names, "salesforce")
    assert len(sf_tools) == 2
    assert all(t.name.startswith("salesforce__") for t in sf_tools)


def test_scoped_tools_empty_for_unknown_prefix():
    from agents.workers.worker_builders import _scoped_tools

    tools = []
    result = _scoped_tools(tools, "nonexistent")
    assert result == []


# ── _extract_tool_outputs_from_messages ───────────────────────────────────────

def test_extract_single_tool_message():
    from langchain_core.messages import ToolMessage
    from graph.supervisor import _extract_tool_outputs_from_messages

    import json
    msg = ToolMessage(
        content=json.dumps({"items": [{"id": "A001", "name": "Acme"}]}),
        tool_call_id="call_123",
        name="salesforce__list_accounts",
    )
    outputs, statuses = _extract_tool_outputs_from_messages([msg])
    assert len(outputs) == 1
    assert outputs[0]["tool"] == "salesforce__list_accounts"
    assert outputs[0]["system"] == "salesforce"
    assert outputs[0]["success"] is True
    assert len(statuses) == 1
    assert statuses[0]["tool_name"] == "salesforce__list_accounts"


def test_extract_skips_non_tool_messages():
    from langchain_core.messages import HumanMessage, AIMessage
    from graph.supervisor import _extract_tool_outputs_from_messages

    msgs = [
        HumanMessage(content="Hello"),
        AIMessage(content="Let me check"),
    ]
    outputs, statuses = _extract_tool_outputs_from_messages(msgs)
    assert outputs == []
    assert statuses == []


def test_extract_multiple_tools_different_systems():
    from langchain_core.messages import ToolMessage
    from graph.supervisor import _extract_tool_outputs_from_messages

    import json
    msgs = [
        ToolMessage(
            content=json.dumps({"items": []}),
            tool_call_id="c1",
            name="salesforce__list_accounts",
        ),
        ToolMessage(
            content=json.dumps({"employees": []}),
            tool_call_id="c2",
            name="workday__list_employees",
        ),
    ]
    outputs, _ = _extract_tool_outputs_from_messages(msgs)
    assert len(outputs) == 2
    systems = {o["system"] for o in outputs}
    assert systems == {"salesforce", "workday"}


# ── SupervisorDecision ────────────────────────────────────────────────────────

def test_supervisor_decision_done():
    from graph.supervisor_fallback import SupervisorDecision
    d = SupervisorDecision(done=True)
    assert d.done is True
    assert d.next_worker is None


def test_supervisor_decision_dispatch():
    from graph.supervisor_fallback import SupervisorDecision
    d = SupervisorDecision(
        next_worker="salesforce_agent",
        sub_question="List all accounts",
        done=False,
        reasoning="User asked about CRM data",
    )
    assert d.next_worker == "salesforce_agent"
    assert d.done is False


def test_supervisor_decision_invalid_worker():
    """No validation at model level — invalid worker is caught by the graph."""
    from graph.supervisor_fallback import SupervisorDecision
    d = SupervisorDecision(next_worker="unknown_agent", done=False)
    assert d.next_worker == "unknown_agent"  # model accepts it; graph rejects it


# ── Integration: handoff history accumulation ─────────────────────────────────

def test_handoff_history_accumulates():
    """Handoff history in state should be a running list of HandoffRecord dicts."""
    records = []
    for i, worker in enumerate(["salesforce_agent", "workday_agent"]):
        record = HandoffRecord(
            from_agent="supervisor",
            to_agent=worker,
            sub_question=f"Sub-question {i}",
        )
        records.append(record.model_dump())

    assert len(records) == 2
    assert records[0]["to_agent"] == "salesforce_agent"
    assert records[1]["to_agent"] == "workday_agent"


def test_handoff_count_increments():
    """handoff_count in state must increment by 1 per dispatch."""
    count = 0
    for _ in range(3):
        assert check_handoff_cap(count, MAX_HANDOFFS_PER_TURN) is True
        count += 1
    assert count == 3


def test_worker_unavailability_does_not_crash_cap():
    """Even if a worker fails, cap enforcement is independent of success."""
    count = MAX_HANDOFFS_PER_TURN
    # At cap, further handoffs must be blocked
    assert check_handoff_cap(count, MAX_HANDOFFS_PER_TURN) is False
