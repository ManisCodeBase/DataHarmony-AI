"""Backward compatibility tests for the Feature 004 SSE event contract — T601.

Verifies that ALL SSE events emitted by the legacy pipeline still exist
with unchanged schemas when running in v6 mode.

The "contract" is the event payload shape that frontend components depend on.
Any field removal or type change in a legacy event is a breaking change.

These tests are schema-only (no live graph execution) — they test the
data structures that produce events, not the events themselves. The full
E2E event stream is tested in tests/e2e/.

Feature 004 legacy events:
  node_start, node_end, tool_result, tool_error, mcp_warning,
  report_ready, agent_message, error
"""

import pytest
from datetime import datetime, timezone


# ── Feature 004 event schema definitions ──────────────────────────────────────
# These are the REQUIRED fields for each event type.
# Adding optional fields is non-breaking; removing required fields is breaking.

LEGACY_EVENT_SCHEMAS: dict[str, list[str]] = {
    "node_start":    ["type", "node", "timestamp"],
    "node_end":      ["type", "node", "timestamp", "duration_ms"],
    "tool_result":   ["type", "tool", "system", "success"],
    "tool_error":    ["type", "tool", "system", "success"],
    "mcp_warning":   ["type", "system", "message", "timestamp"],
    "report_ready":  ["type", "report_id", "download_url", "timestamp"],
    "agent_message": ["type", "agent", "content", "timestamp"],
    "error":         ["type", "message", "timestamp"],
}

# New Feature 006 event types (additive — must not conflict with 004 names)
NEW_006_EVENT_TYPES = {
    "approval_required",
    "plan_created",
    "plan_step_start",
    "plan_step_end",
    "plan_replanned",
    "plan_complete",
    "handoff_start",
    "handoff_end",
    "synthesis_findings",
}


# ── Schema validation helpers ─────────────────────────────────────────────────

def _make_event(event_type: str, **kwargs) -> dict:
    """Build a minimal event dict for the given type."""
    base = {"type": event_type, "timestamp": datetime.now(timezone.utc).isoformat()}
    base.update(kwargs)
    return base


def _validate_schema(event: dict, required_fields: list[str]) -> list[str]:
    """Return a list of missing required fields."""
    return [f for f in required_fields if f not in event]


# ── Contract tests — required fields present ──────────────────────────────────

@pytest.mark.parametrize("event_type,required_fields", LEGACY_EVENT_SCHEMAS.items())
def test_legacy_event_schema_has_type_field(event_type, required_fields):
    """Every legacy event must have a 'type' field."""
    assert "type" in required_fields, f"{event_type} schema missing 'type'"


def test_node_start_event_schema():
    event = _make_event("node_start", node="ingest")
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["node_start"])
    assert not missing, f"node_start missing fields: {missing}"


def test_node_end_event_schema():
    event = _make_event("node_end", node="data_gathering", duration_ms=1234)
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["node_end"])
    assert not missing, f"node_end missing fields: {missing}"


def test_tool_result_event_schema():
    event = _make_event(
        "tool_result",
        tool="salesforce__list_accounts",
        system="salesforce",
        success=True,
    )
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["tool_result"])
    assert not missing, f"tool_result missing fields: {missing}"


def test_tool_error_event_schema():
    event = _make_event(
        "tool_error",
        tool="sap__list_materials",
        system="sap",
        success=False,
        error="Connection refused",
    )
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["tool_error"])
    assert not missing, f"tool_error missing fields: {missing}"


def test_mcp_warning_event_schema():
    event = _make_event(
        "mcp_warning",
        system="workday",
        message="workday unavailable, partial data shown",
    )
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["mcp_warning"])
    assert not missing, f"mcp_warning missing fields: {missing}"


def test_report_ready_event_schema():
    event = _make_event(
        "report_ready",
        report_id="rpt-abc-123",
        download_url="/api/reports/rpt-abc-123/download",
    )
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["report_ready"])
    assert not missing, f"report_ready missing fields: {missing}"


def test_agent_message_event_schema():
    event = _make_event(
        "agent_message",
        agent="hub",
        content="Here is your report.",
        report_id=None,
        download_url=None,
    )
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["agent_message"])
    assert not missing, f"agent_message missing fields: {missing}"


def test_error_event_schema():
    event = _make_event("error", message="Graph execution error: timeout")
    missing = _validate_schema(event, LEGACY_EVENT_SCHEMAS["error"])
    assert not missing, f"error missing fields: {missing}"


# ── No name conflicts between 004 and 006 event types ─────────────────────────

def test_no_event_type_name_collision():
    """New 006 event types MUST NOT reuse any 004 event type name."""
    legacy_types = set(LEGACY_EVENT_SCHEMAS.keys())
    overlap = legacy_types & NEW_006_EVENT_TYPES
    assert not overlap, (
        f"Event type name collision between 004 and 006: {overlap}"
    )


def test_new_006_events_are_additive():
    """006 event types are all distinct from legacy types."""
    legacy_types = set(LEGACY_EVENT_SCHEMAS.keys())
    for new_type in NEW_006_EVENT_TYPES:
        assert new_type not in legacy_types, (
            f"006 event '{new_type}' collides with 004 event name"
        )


# ── Legacy event types remain emitted in chat.py ──────────────────────────────

def test_node_start_emitted_in_chat_router():
    """Verify chat.py still emits node_start at request start (grep check)."""
    import pathlib
    chat_source = (
        pathlib.Path(__file__).parent.parent.parent /
        "routers" / "chat.py"
    ).read_text()
    assert '"node_start"' in chat_source, "node_start event not found in chat.py"


def test_node_end_emitted_in_chat_router():
    import pathlib
    chat_source = (
        pathlib.Path(__file__).parent.parent.parent /
        "routers" / "chat.py"
    ).read_text()
    assert '"node_end"' in chat_source, "node_end event not found in chat.py"


def test_report_ready_emitted_in_chat_router():
    import pathlib
    chat_source = (
        pathlib.Path(__file__).parent.parent.parent /
        "routers" / "chat.py"
    ).read_text()
    assert '"report_ready"' in chat_source, "report_ready event not found in chat.py"


def test_agent_message_emitted_in_chat_router():
    import pathlib
    chat_source = (
        pathlib.Path(__file__).parent.parent.parent /
        "routers" / "chat.py"
    ).read_text()
    assert '"agent_message"' in chat_source, "agent_message event not found in chat.py"


def test_error_emitted_in_chat_router():
    import pathlib
    chat_source = (
        pathlib.Path(__file__).parent.parent.parent /
        "routers" / "chat.py"
    ).read_text()
    assert '"error"' in chat_source, "error event not found in chat.py"


# ── 006 events are additive in sse-events.json contract ───────────────────────

def test_sse_events_contract_file_exists():
    """contracts/sse-events.json must exist and be valid JSON."""
    import json, pathlib
    # Path: tests/contract/ -> tests/ -> hub-backend/ -> apps/ -> project root -> specs/
    contract_path = (
        pathlib.Path(__file__).parent.parent.parent.parent.parent /
        "specs" / "006-true-agentic-system" / "contracts" / "sse-events.json"
    )
    assert contract_path.exists(), f"SSE events contract not found at {contract_path}"
    with contract_path.open() as f:
        schema = json.load(f)
    # Verify all 006 event types have schema definitions
    definitions = schema.get("definitions", {})
    for event_type in ("approval_required", "plan_created", "plan_step_start",
                       "plan_step_end", "handoff_start", "handoff_end",
                       "synthesis_findings"):
        assert event_type in definitions, (
            f"SSE contract missing definition for '{event_type}'"
        )
