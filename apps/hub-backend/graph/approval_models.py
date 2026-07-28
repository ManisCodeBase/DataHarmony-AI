"""Approval models for the Human-in-the-Loop write approval gate.

Spec ref: data-model.md §2.2
Task: T201 (Wave 2 — HITL)
"""

from datetime import datetime, timezone, timedelta
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

from graph.constants import APPROVAL_TIMEOUT_MIN


class ApprovalRequest(BaseModel):
    """Payload emitted via LangGraph interrupt() when a write tool is about to execute.

    Serialised into the checkpoint and into hub.pending_approvals.  Also sent
    verbatim as the data payload of the SSE approval_required event.
    """

    tool_name: str = Field(..., description="Exact MCP tool name, e.g. salesforce__create_account")
    system: Literal["salesforce", "sap", "workday", "jira", "local"]
    operation: Literal["create", "update", "delete"]
    tool_args: dict[str, Any] = Field(default_factory=dict)
    diff_preview: Optional[dict[str, Any]] = Field(
        default=None,
        description='For updates: {"before": {...}, "after": {...}}. For creates: {"before": null, "after": {...}}.',
    )
    human_summary: str = Field(
        ...,
        max_length=300,
        description="One-sentence human-readable description of the proposed operation.",
    )
    proposed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO-8601 UTC timestamp when interrupt was triggered.",
    )
    expires_at: str = Field(
        default_factory=lambda: (
            datetime.now(timezone.utc) + timedelta(minutes=APPROVAL_TIMEOUT_MIN)
        ).isoformat(),
        description="ISO-8601 UTC timestamp after which the approval auto-rejects.",
    )
    # Populated by the stream handler in chat.py when the interrupt is detected.
    # Needed by the resume endpoint for optimistic concurrency guard.
    checkpoint_id: Optional[str] = Field(
        default=None,
        description="LangGraph checkpoint_id at the time of interrupt. Set by stream handler.",
    )
    thread_id: Optional[str] = Field(
        default=None,
        description="Conversation thread UUID. Set by stream handler.",
    )


class ApprovalDecision(BaseModel):
    """Payload sent to POST /api/chat/{thread_id}/resume.

    The decision dict is passed directly to Command(resume=...) so LangGraph
    delivers it as the return value of interrupt() inside the approval gate.
    """

    decision: Literal["approve", "reject", "modify", "timeout"]
    args: Optional[dict[str, Any]] = Field(
        default=None,
        description="Modified tool args. Required when decision=modify.",
    )
    reason: Optional[str] = Field(
        default=None,
        description="Optional human-readable reason (used for reject/timeout).",
    )

    def to_resume_payload(self) -> dict[str, Any]:
        """Return the dict that is passed to Command(resume=...) in the graph."""
        payload: dict[str, Any] = {"decision": self.decision}
        if self.args is not None:
            payload["args"] = self.args
        if self.reason is not None:
            payload["reason"] = self.reason
        return payload
