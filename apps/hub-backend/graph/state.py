"""LangGraph GraphState definition — feature 004 baseline + feature 006 extensions."""

import operator
from datetime import datetime, timezone
from typing import Annotated, Any, Literal, Optional
from typing_extensions import TypedDict
from langgraph.graph import add_messages


MAX_NODE_LOG_ENTRIES = 6
MAX_RETRY_COUNT = 3


class OperationStatus(TypedDict):
    system: str
    tool_name: str
    operation: str
    success: bool
    error_message: Optional[str]


class NodeLogEntry(TypedDict):
    node: str
    started_at: str
    ended_at: Optional[str]
    duration_ms: Optional[float]
    status: str
    tool_calls: list[dict[str, Any]]


class GraphState(TypedDict):
    # ── Feature 004 fields (unchanged) ──────────────────────────────────────
    messages: Annotated[list, add_messages]
    intent: Literal["read_report", "write_update", "mixed", "clarification_needed", "unknown"]
    active_agent: str
    tool_outputs: list[dict[str, Any]]
    operation_statuses: list[OperationStatus]
    validation_results: dict[str, Any]
    cross_system_dependencies_met: bool
    markdown_report: Optional[str]
    pdf_bytes: Optional[bytes]
    report_metadata: Optional[dict[str, Any]]
    trace_id: str
    span_ids: list[str]
    node_execution_log: list[NodeLogEntry]
    retry_count: int

    # ── Feature 006 — Wave 1: Persistent Memory ────────────────────────────
    thread_id: str  # UUID v4; set by chat router before graph invocation

    # ── Feature 006 — Wave 2: HITL Approval (added in T201) ──────────────
    pending_approval: Optional[dict[str, Any]]  # serialised ApprovalRequest

    # ── Feature 006 — Wave 3: Plan-and-Execute (added in T301) ──────────
    plan: Optional[dict[str, Any]]              # serialised Plan
    plan_step_results: list[dict[str, Any]]     # serialised PlanStepResult list
    current_step_index: int                     # executor cursor
    replan_count: int                           # max MAX_REPLANS_PER_TURN

    # ── Feature 006 — Wave 4: Synthesis (added in T401) ─────────────────
    synthesis_findings: Optional[dict[str, Any]]  # serialised SynthesisFindings

    # ── Feature 006 — Wave 5: Supervisor (added in T503) ────────────────
    handoff_history: list[dict[str, Any]]       # serialised HandoffRecord list
    handoff_count: int                          # capped at MAX_HANDOFFS_PER_TURN

    # ── SSE event pipeline (all waves) ─────────────────────────────
    # Nodes append SSE event dicts here; the stream handler in chat.py emits
    # them when it processes each node_update from graph.astream().
    # Annotated with operator.add so updates ACCUMULATE across nodes instead
    # of replacing each other.
    pending_sse_events: Annotated[list[dict[str, Any]], operator.add]


def create_initial_state(message: str, trace_id: str, thread_id: Optional[str] = None) -> dict[str, Any]:
    """Factory for initial graph state.

    thread_id is optional here — the chat router always sets it before calling
    graph.astream() so that checkpointing works correctly.
    """
    from langchain_core.messages import HumanMessage
    import uuid

    return {
        "messages": [HumanMessage(content=message)],
        "intent": "unknown",
        "active_agent": "ingest",
        "tool_outputs": [],
        "operation_statuses": [],
        "validation_results": {},
        "cross_system_dependencies_met": False,
        "markdown_report": None,
        "pdf_bytes": None,
        "report_metadata": None,
        "trace_id": trace_id,
        "span_ids": [],
        "node_execution_log": [],
        "retry_count": 0,
        # 006 fields
        "thread_id": thread_id or str(uuid.uuid4()),
        "pending_approval": None,
        "plan": None,
        "plan_step_results": [],
        "current_step_index": 0,
        "replan_count": 0,
        "synthesis_findings": None,
        "handoff_history": [],
        "handoff_count": 0,
        "pending_sse_events": [],
    }


def log_node_start(state: GraphState, node: str) -> NodeLogEntry:
    """Create a new log entry for node start."""
    return NodeLogEntry(
        node=node,
        started_at=datetime.now(timezone.utc).isoformat(),
        ended_at=None,
        duration_ms=None,
        status="running",
        tool_calls=[],
    )


def log_node_end(entry: NodeLogEntry, status: str = "completed") -> NodeLogEntry:
    """Finalize a log entry with end time and duration."""
    started = datetime.fromisoformat(entry["started_at"])
    ended = datetime.now(timezone.utc)
    duration = (ended - started).total_seconds() * 1000
    return NodeLogEntry(
        node=entry["node"],
        started_at=entry["started_at"],
        ended_at=ended.isoformat(),
        duration_ms=round(duration, 2),
        status=status,
        tool_calls=entry["tool_calls"],
    )
