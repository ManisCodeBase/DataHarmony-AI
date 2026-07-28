"""Pydantic schemas for the Hub backend API."""

import uuid
from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, ConfigDict


# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    thread_id: Optional[str] = Field(
        default=None,
        description="UUID of an existing conversation. Omit or set null to start a new thread.",
    )
    # Kept for backward-compat with feature 004 clients that sent session_id
    session_id: Optional[str] = Field(default=None, exclude=True)


# ── HITL Resume (Wave 2) ──────────────────────────────────────────────────

class ResumeRequest(BaseModel):
    decision: Literal["approve", "reject", "modify"] = Field(
        ...,
        description="User's decision on the pending write operation.",
    )
    checkpoint_id: str = Field(
        ...,
        description="checkpoint_id from the approval_required SSE event. "
                    "Used for optimistic concurrency — server returns 409 if stale.",
    )
    args: Optional[dict[str, Any]] = Field(
        default=None,
        description="Modified tool args. Required when decision=modify.",
    )
    reason: Optional[str] = Field(
        default=None,
        description="Optional human reason for rejection.",
    )


class ResumeResponse(BaseModel):
    status: Literal["resumed"] = "resumed"
    thread_id: str
    decision: str


# ── Conversations (Wave 1) ────────────────────────────────────────────────

class ConversationResponse(BaseModel):
    thread_id: uuid.UUID
    title: Optional[str] = None
    turn_count: int
    last_activity: datetime
    created_at: datetime
    has_pending_approval: bool = False

    model_config = {"from_attributes": True}


class ConversationListResponse(BaseModel):
    conversations: list[ConversationResponse]
    total: int


# ── Report Archive ────────────────────────────────────────────────────────

class ReportMetadata(BaseModel):
    system_sources: list[str] = Field(default_factory=list)
    tool_count: int = 0
    partial_results: bool = False
    warning_messages: list[str] = Field(default_factory=list)


class ReportArchiveCreate(BaseModel):
    filename: str
    intent: str
    trace_id: str
    pdf_path: str
    file_size_bytes: int
    metadata: ReportMetadata = Field(default_factory=ReportMetadata)


class ReportArchiveResponse(BaseModel):
    id: uuid.UUID
    filename: str
    intent: str
    trace_id: str
    file_size_bytes: int
    metadata: dict[str, Any]
    created_at: datetime
    expires_at: datetime
    download_url: str

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    reports: list[ReportArchiveResponse]
    total: int
    page: int
    limit: int


# ── Health ────────────────────────────────────────────────────────────────

class MCPServerStatus(BaseModel):
    connected: bool
    tools: int
    error: Optional[str] = None


class CheckpointerStatus(BaseModel):
    connected: bool
    error: Optional[str] = None


class HealthResponse(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    status: Literal["ok", "degraded", "down"]
    mcp_servers: dict[str, Any]  # MCPServerStatus instances — Any avoids Pydantic v2 strict re-validation
    total_tools_available: int
    total_tools_expected: int
    # Added in feature 006 — only present when HUB_MODE=v6_memory+
    checkpointer: Optional[CheckpointerStatus] = None


# ── SSE Events ────────────────────────────────────────────────────────────

class BaseSSEEvent(BaseModel):
    type: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class NodeStartEvent(BaseSSEEvent):
    type: Literal["node_start"] = "node_start"
    node: str



# ── Report Archive ─────────────────────────────────────────────────────────────

class ReportMetadata(BaseModel):
    system_sources: list[str] = Field(default_factory=list)
    tool_count: int = 0
    partial_results: bool = False
    warning_messages: list[str] = Field(default_factory=list)


class ReportArchiveCreate(BaseModel):
    filename: str
    intent: str
    trace_id: str
    pdf_path: str
    file_size_bytes: int
    metadata: ReportMetadata = Field(default_factory=ReportMetadata)


class ReportArchiveResponse(BaseModel):
    id: uuid.UUID
    filename: str
    intent: str
    trace_id: str
    file_size_bytes: int
    metadata: dict[str, Any]
    created_at: datetime
    expires_at: datetime
    download_url: str

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    reports: list[ReportArchiveResponse]
    total: int
    page: int
    limit: int


# ── Health ────────────────────────────────────────────────────────────────────

class MCPServerStatus(BaseModel):
    connected: bool
    tools: int
    error: Optional[str] = None


# ── SSE Events ────────────────────────────────────────────────────────────────

class BaseSSEEvent(BaseModel):
    type: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class NodeStartEvent(BaseSSEEvent):
    type: Literal["node_start"] = "node_start"
    node: str


class NodeEndEvent(BaseSSEEvent):
    type: Literal["node_end"] = "node_end"
    node: str
    duration_ms: float


class ToolCallEvent(BaseSSEEvent):
    type: Literal["tool_call"] = "tool_call"
    tool: str
    system: str
    args: dict[str, Any]


class ToolResultEvent(BaseSSEEvent):
    type: Literal["tool_result"] = "tool_result"
    tool: str
    success: bool
    duration_ms: float


class ToolErrorEvent(BaseSSEEvent):
    type: Literal["tool_error"] = "tool_error"
    tool: str
    error: str


class AgentMessageEvent(BaseSSEEvent):
    type: Literal["agent_message"] = "agent_message"
    agent: str
    content: str


class ClarificationNeededEvent(BaseSSEEvent):
    type: Literal["clarification_needed"] = "clarification_needed"
    question: str


class MCPWarningEvent(BaseSSEEvent):
    type: Literal["mcp_warning"] = "mcp_warning"
    system: str
    message: str


class ReportReadyEvent(BaseSSEEvent):
    type: Literal["report_ready"] = "report_ready"
    report_id: str
    download_url: str


class ErrorEvent(BaseSSEEvent):
    type: Literal["error"] = "error"
    message: str


# ── Traces ────────────────────────────────────────────────────────────────────

class NodeLogEntry(BaseModel):
    node: str
    started_at: str
    ended_at: Optional[str] = None
    duration_ms: Optional[float] = None
    status: Literal["running", "completed", "failed"] = "running"
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class TraceResponse(BaseModel):
    trace_id: str
    entries: list[NodeLogEntry]
