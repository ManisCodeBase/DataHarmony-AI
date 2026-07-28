# True Agentic System - Data Model

**Feature ID:** 006-true-agentic-system
**Spec Reference:** [spec.md](./spec.md)
**Plan Reference:** [plan.md](./plan.md)
**Created:** 2026-07-12

---

## 1. Database Schema

All new tables live in the existing `hub` schema. No changes to `salesforce`, `sap`, `workday`, `jira`, or `local` schemas.

### 1.1 LangGraph Checkpoint Tables

Created **idempotently** by `AsyncPostgresSaver.setup()` at Hub backend startup. Do not hand-write DDL — LangGraph owns this schema.

Approximate structure (LangGraph 0.6.x, `langgraph-checkpoint-postgres` 2.x):

```sql
-- Created automatically by AsyncPostgresSaver.setup()
CREATE TABLE IF NOT EXISTS hub.langgraph_checkpoints (
    thread_id      TEXT NOT NULL,
    checkpoint_ns  TEXT NOT NULL DEFAULT '',
    checkpoint_id  TEXT NOT NULL,
    parent_checkpoint_id TEXT,
    type           TEXT,
    checkpoint     JSONB NOT NULL,
    metadata       JSONB NOT NULL DEFAULT '{}',
    created_at     TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);

CREATE TABLE IF NOT EXISTS hub.langgraph_checkpoint_writes (
    thread_id     TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    checkpoint_id TEXT NOT NULL,
    task_id       TEXT NOT NULL,
    idx           INTEGER NOT NULL,
    channel       TEXT NOT NULL,
    type          TEXT,
    value         JSONB,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
);

CREATE TABLE IF NOT EXISTS hub.langgraph_checkpoint_blobs (
    thread_id    TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    channel      TEXT NOT NULL,
    version      TEXT NOT NULL,
    type         TEXT,
    blob         BYTEA,
    PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
);

CREATE INDEX IF NOT EXISTS idx_langgraph_checkpoints_thread
    ON hub.langgraph_checkpoints(thread_id, created_at DESC);
```

**Retention:** managed by `hub-backend/routers/cleanup_router.py` — deletes rows where `created_at < NOW() - INTERVAL '30 days'`.

### 1.2 Conversation Index

Denormalized view for fast `/api/conversations` listing without scanning checkpoints:

```sql
CREATE TABLE IF NOT EXISTS hub.conversations (
    thread_id                  UUID PRIMARY KEY,
    title                      VARCHAR(255),           -- first user message truncated to 255 chars
    turn_count                 INTEGER NOT NULL DEFAULT 0,
    last_activity              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    session_hint               VARCHAR(64),            -- opaque session identifier for demo-scoped access
    pending_approval_expires_at TIMESTAMPTZ             -- non-null while an approval is pending; used by health display
);

CREATE INDEX idx_conversations_last_activity
    ON hub.conversations(last_activity DESC);
```

Updated by a lightweight post-turn hook on the graph.

### 1.3 Pending Approvals Side-Table

A lightweight, directly-queryable side-table that enables the approval timeout sweeper to find stale approvals **without deserializing checkpoint JSONB blobs**. This is the canonical mechanism for Gap 2 (approval timeout) — the sweeper queries this table by `expires_at`, then resumes the matching graph thread.

```sql
CREATE TABLE IF NOT EXISTS hub.pending_approvals (
    thread_id       UUID NOT NULL,
    checkpoint_id   TEXT NOT NULL,          -- used for optimistic concurrency guard (409 check)
    tool_name       VARCHAR(120) NOT NULL,
    system          VARCHAR(32) NOT NULL,   -- salesforce | sap | workday | jira | local
    operation       VARCHAR(16) NOT NULL,   -- create | update | delete
    proposed_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ NOT NULL,   -- proposed_at + 15 minutes
    PRIMARY KEY (thread_id, checkpoint_id)
);

CREATE INDEX idx_pending_approvals_expires_at
    ON hub.pending_approvals(expires_at ASC);  -- supports efficient sweeper query
```

**Lifecycle:**
- **INSERT** — when `write_approval_gate` calls `interrupt(...)`: insert one row.
- **DELETE** — when `POST /api/chat/{thread_id}/resume` succeeds (any decision): delete the row.
- **SWEPT** — when the background sweeper finds `expires_at < NOW()`: resume with `timeout` decision, then delete.

**Concurrent approval guard:** The resume endpoint loads the latest checkpoint from `AsyncPostgresSaver`, compares the stored `checkpoint_id` with the `checkpoint_id` from the request body and from `hub.pending_approvals`. If any mismatch is found, return `HTTP 409 Conflict` — prevents two browser tabs from double-approving the same write operation.

### 1.4 Existing Tables (unchanged)

- `hub.report_archive` — from feature 004; used as-is.
- `salesforce.*`, `sap.*`, `workday.*`, `jira.*`, `local.*` — untouched.

---

## 2. Pydantic Models

### 2.1 Plan Models

```python
# apps/hub-backend/agents/plan_models.py
from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

class PlanStep(BaseModel):
    """A single step in an execution plan."""
    index: int = Field(..., ge=0, le=9)
    tool_name: str                              # e.g. "salesforce__list_opportunities"
    system: Literal["salesforce","sap","workday","jira","local"]
    operation: Literal["read","create","update","delete"]
    args_template: dict = Field(default_factory=dict)
    depends_on: list[int] = Field(default_factory=list)
    reasoning: str = Field(..., max_length=300)   # why this step is needed

class Plan(BaseModel):
    """An ordered execution plan produced by the planner LLM."""
    goal: str = Field(..., max_length=500)
    steps: list[PlanStep] = Field(..., min_length=1, max_length=10)

    @model_validator(mode="after")
    def _validate_dag(self) -> "Plan":
        indices = {s.index for s in self.steps}
        for step in self.steps:
            if any(d not in indices for d in step.depends_on):
                raise ValueError(f"Step {step.index} depends on missing step")
            if any(d >= step.index for d in step.depends_on):
                raise ValueError(f"Step {step.index} has forward or self dependency")
        return self


class PlanStepResult(BaseModel):
    """Outcome of executing one PlanStep."""
    step_index: int
    tool_name: str
    resolved_args: dict
    success: bool
    result: Optional[dict] = None
    error_message: Optional[str] = None
    duration_ms: float
    started_at: str          # ISO-8601 UTC
    ended_at: str
```

### 2.2 Approval Models

```python
# apps/hub-backend/graph/approval_models.py
from typing import Literal, Optional
from pydantic import BaseModel, Field

class ApprovalRequest(BaseModel):
    """Payload emitted via `interrupt()` when a write is pending."""
    tool_name:     str
    system:        Literal["salesforce","sap","workday","jira","local"]
    operation:     Literal["create","update","delete"]
    tool_args:     dict
    diff_preview:  Optional[dict] = None       # {"before": {...}, "after": {...}}
    human_summary: str                          # LLM-generated one-liner
    proposed_at:   str                          # ISO-8601 UTC
    expires_at:    str                          # proposed_at + 15 min

class ApprovalDecision(BaseModel):
    """Payload sent to `POST /api/chat/{thread_id}/resume`."""
    decision: Literal["approve","reject","modify","timeout"]
    args: Optional[dict] = None                 # required when decision == "modify"
    reason: Optional[str] = None                # optional for reject/timeout
```

### 2.3 Synthesis Models

```python
# apps/hub-backend/agents/synthesis_models.py
from typing import Literal
from pydantic import BaseModel, Field

class Correlation(BaseModel):
    systems:     list[str] = Field(..., min_length=2)
    join_key:    str                            # e.g. "employee_id"
    matched_ids: list[str] = Field(default_factory=list)
    finding:     str = Field(..., max_length=500)

class Anomaly(BaseModel):
    system:      str
    entity_id:   str
    field:       str
    value:       str
    expected:    str
    severity:    Literal["low","medium","high"]

class RiskFlag(BaseModel):
    title:       str = Field(..., max_length=120)
    description: str = Field(..., max_length=500)
    systems_involved: list[str]
    severity:    Literal["low","medium","high"]

class Recommendation(BaseModel):
    title:       str = Field(..., max_length=120)
    action:      str = Field(..., max_length=500)
    priority:    Literal["low","medium","high"]

class SynthesisFindings(BaseModel):
    correlations:    list[Correlation]    = Field(default_factory=list)
    anomalies:       list[Anomaly]        = Field(default_factory=list)
    risk_flags:      list[RiskFlag]       = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not (self.correlations or self.anomalies
                    or self.risk_flags or self.recommendations)
```

### 2.4 Handoff Record

```python
# apps/hub-backend/graph/handoff_models.py
from typing import Optional
from pydantic import BaseModel

class HandoffRecord(BaseModel):
    from_agent:      str
    to_agent:        str
    sub_question:    str
    started_at:      str
    ended_at:        Optional[str] = None
    result_summary:  Optional[str] = None
    success:         Optional[bool] = None
```

### 2.5 Extended `GraphState`

```python
# apps/hub-backend/graph/state.py — additive fields
from typing import Annotated, Literal, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class GraphState(TypedDict):
    # --- existing (feature 004) ---
    messages:                       Annotated[list, add_messages]
    intent:                         Literal["read_report","write_update","mixed","clarification_needed","unknown"]
    active_agent:                   str
    tool_outputs:                   list[dict]
    operation_statuses:             list["OperationStatus"]
    validation_results:             dict
    cross_system_dependencies_met:  bool
    markdown_report:                Optional[str]
    pdf_bytes:                      Optional[bytes]
    report_metadata:                Optional[dict]
    trace_id:                       str
    span_ids:                       list[str]
    node_execution_log:             list["NodeLogEntry"]
    retry_count:                    int

    # --- new in feature 006 ---
    thread_id:                      str
    plan:                           Optional["Plan"]
    plan_step_results:              list["PlanStepResult"]
    current_step_index:             int
    synthesis_findings:             Optional["SynthesisFindings"]
    pending_approval:               Optional["ApprovalRequest"]
    handoff_history:                list["HandoffRecord"]
    handoff_count:                  int
    replan_count:                   int
    hub_mode:                       Literal[
        "legacy","v6_memory","v6_hitl","v6_planexec","v6_synthesis","v6"
    ]
```

### 2.6 Worker Subgraph State

Workers run in their own subgraphs with a **scoped state** — supervisor passes only the relevant slice.

```python
# apps/hub-backend/agents/workers/worker_state.py
from typing_extensions import TypedDict

class WorkerState(TypedDict):
    sub_question:        str
    system:              str
    tools_available:     list[str]
    plan:                Optional["Plan"]
    plan_step_results:   list["PlanStepResult"]
    current_step_index:  int
    pending_approval:    Optional["ApprovalRequest"]
    approval_decision:   Optional["ApprovalDecision"]
    replan_count:        int
    parent_thread_id:    str           # for OTel + checkpointing continuity
```

---

## 3. API Request / Response Schemas

### 3.1 Chat (extended)

```python
# apps/hub-backend/schemas.py — additive
class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None       # NEW

class ChatResponse(BaseModel):
    thread_id: str                        # NEW — always returned
    turn_id: str
    sse_url: str                          # e.g. /api/graph/events?thread_id=...
```

### 3.2 Resume

```python
class ResumeRequest(BaseModel):
    decision: Literal["approve","reject","modify"]
    args: Optional[dict] = None
    reason: Optional[str] = None

class ResumeResponse(BaseModel):
    status: Literal["resumed","stale","not_found"]
    checkpoint_id: str
```

### 3.3 Conversations

```python
class ConversationSummary(BaseModel):
    thread_id: str
    title: str
    turn_count: int
    last_activity: datetime
    created_at: datetime

class ConversationDetail(BaseModel):
    thread_id: str
    messages: list[dict]        # OpenAI-compat format
    turn_count: int
    last_activity: datetime
```

---

## 4. SSE Event Payload Schemas

Full JSON Schemas live in `contracts/sse-events.json`. Selected examples:

```json
{
  "$id": "https://spec.local/006/sse/approval_required",
  "type": "object",
  "required": ["thread_id","checkpoint_id","tool_name","system","tool_args","human_summary","expires_at"],
  "properties": {
    "thread_id":     {"type":"string","format":"uuid"},
    "checkpoint_id": {"type":"string"},
    "tool_name":     {"type":"string"},
    "system":        {"enum":["salesforce","sap","workday","jira","local"]},
    "operation":     {"enum":["create","update","delete"]},
    "tool_args":     {"type":"object"},
    "diff_preview":  {"type":"object","additionalProperties": true},
    "human_summary": {"type":"string","maxLength":300},
    "expires_at":    {"type":"string","format":"date-time"}
  }
}
```

```json
{
  "$id": "https://spec.local/006/sse/plan_created",
  "type": "object",
  "required": ["steps"],
  "properties": {
    "steps": {
      "type":"array",
      "maxItems": 10,
      "items": { "$ref": "#/definitions/PlanStep" }
    },
    "estimated_duration_ms": { "type":"number" }
  }
}
```

---

## 5. Entity Relationships

```mermaid
erDiagram
    conversations ||--o{ langgraph_checkpoints : "has many"
    conversations ||--o| pending_approvals : "has at most one active"
    langgraph_checkpoints ||--o{ langgraph_checkpoint_writes : "has many"
    langgraph_checkpoints ||--o{ langgraph_checkpoint_blobs : "has many"
    conversations ||--o{ report_archive : "produces (via trace_id)"

    conversations {
        uuid thread_id PK
        varchar title
        int turn_count
        timestamptz last_activity
        timestamptz created_at
        timestamptz pending_approval_expires_at
    }
    pending_approvals {
        uuid thread_id PK,FK
        text checkpoint_id PK
        varchar tool_name
        varchar system
        varchar operation
        timestamptz proposed_at
        timestamptz expires_at
    }
    langgraph_checkpoints {
        text thread_id PK,FK
        text checkpoint_ns PK
        text checkpoint_id PK
        jsonb checkpoint
        jsonb metadata
    }
    report_archive {
        uuid id PK
        varchar filename
        varchar trace_id
        varchar intent
    }
```

---

## 6. Data Migration Strategy

- **Zero destructive migrations.** All new tables use `CREATE TABLE IF NOT EXISTS`.
- **Startup ordering:**
  1. FastAPI startup hook opens `asyncpg` pool to `hub` schema.
  2. `AsyncPostgresSaver(pool).setup()` — creates checkpoint tables if missing.
  3. Alembic migration `006_add_conversations_and_pending_approvals.py` — creates `hub.conversations` and `hub.pending_approvals`.
  4. Health check verifies all 5 tables exist (`langgraph_checkpoints`, `langgraph_checkpoint_writes`, `langgraph_checkpoint_blobs`, `conversations`, `pending_approvals`) and reports `checkpointer: {connected: true}`.
- **Rollback:** dropping all 5 new tables is safe (no FK from feature 004 tables).
- **Data preservation:** Legacy chats (in-memory only, feature 004) do NOT need migration — feature 004 had no persistence.

---

## 7. Storage Sizing Estimates

Assumptions: 100 active threads × 20 turns × 5KB average checkpoint = **10 MB working set**. Peak with cross-system plans: 50KB per checkpoint → **100 MB**. Cleanup after 30 days keeps table bounded. Well within a small Azure Postgres tier.

---

## 8. Constants & Caps (Deterministic)

Defined in `apps/hub-backend/graph/constants.py`:

```python
MAX_PLAN_STEPS       = 10
MAX_REPLANS_PER_TURN =  2
MAX_HANDOFFS_PER_TURN=  8
MAX_RETRIES_PER_STEP =  2
APPROVAL_TIMEOUT_MIN = 15
SYNTHESIS_TIMEOUT_S  = 30
TURN_TIMEOUT_S       = 180
CHECKPOINT_TTL_DAYS  = 30
CONVERSATION_SUMMARIZE_THRESHOLD = 20   # turns
```

These are enforced in Python code and never delegated to the LLM.
