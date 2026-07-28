# Agentic AI Hub - Data Model

**Feature ID:** 004-agentic-hub  
**Created:** 2026-06-22

---

## 1. Database Schema

### 1.1 Schema Isolation

The Hub uses its own PostgreSQL schema: `hub`

```sql
CREATE SCHEMA IF NOT EXISTS hub;
```

### 1.2 Report Archive Table

```sql
CREATE TABLE hub.report_archive (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Report identification
    filename VARCHAR(255) NOT NULL,
    intent VARCHAR(50) NOT NULL,
    trace_id VARCHAR(64) NOT NULL,
    
    -- File storage
    pdf_path VARCHAR(500) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    
    -- Constraints
    -- Note: 'clarification_needed' and 'unknown' intents never reach report compilation
    -- so only read_report / write_update / mixed are stored in practice.
    CONSTRAINT chk_intent CHECK (intent IN ('read_report', 'write_update', 'mixed'))
    -- Implementation note: SQLAlchemy model omits this CHECK constraint in Python models.py;
    -- enforced at application layer (report_compiler only runs for these 3 intents).
);

-- Indexes
CREATE INDEX idx_report_archive_created_at ON hub.report_archive(created_at DESC);
CREATE INDEX idx_report_archive_expires_at ON hub.report_archive(expires_at);
CREATE INDEX idx_report_archive_trace_id ON hub.report_archive(trace_id);
```

### 1.3 Metadata JSONB Structure

```json
{
  "systems_queried": ["salesforce", "sap", "workday"],
  "tool_count": 5,
  "validation_passed": true,
  "partial_data": false,
  "warnings": [],
  "generation_duration_ms": 1250
}
```

---

## 2. Python Models

### 2.1 SQLAlchemy Models

```python
# apps/hub-backend/models.py
from sqlalchemy import Column, String, Integer, DateTime, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from datetime import datetime, timedelta
import uuid

from database import Base

class ReportArchive(Base):
    __tablename__ = "report_archive"
    __table_args__ = (
        CheckConstraint(
            "intent IN ('read_report', 'write_update', 'mixed')",
            name="chk_intent"
        ),
        {"schema": "hub"}
    )
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String(255), nullable=False)
    intent = Column(String(50), nullable=False)
    trace_id = Column(String(64), nullable=False, index=True)
    pdf_path = Column(String(500), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    metadata = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    
    @classmethod
    def create_with_retention(cls, **kwargs) -> "ReportArchive":
        """Create report with 30-day retention."""
        kwargs["expires_at"] = datetime.utcnow() + timedelta(days=30)
        return cls(**kwargs)
```

### 2.2 Pydantic Schemas

```python
# apps/hub-backend/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID

class ReportMetadata(BaseModel):
    systems_queried: list[str] = Field(default_factory=list)
    tool_count: int = 0
    validation_passed: bool = True
    partial_data: bool = False
    warnings: list[str] = Field(default_factory=list)
    generation_duration_ms: int = 0

class ReportArchiveCreate(BaseModel):
    filename: str
    intent: Literal["read_report", "write_update", "mixed"]
    trace_id: str
    pdf_path: str
    file_size_bytes: int
    metadata: ReportMetadata = Field(default_factory=ReportMetadata)

class ReportArchiveResponse(BaseModel):
    id: UUID
    filename: str
    intent: str
    trace_id: str
    file_size_bytes: int
    metadata: ReportMetadata
    created_at: datetime
    download_url: str
    
    class Config:
        from_attributes = True

class ReportListResponse(BaseModel):
    reports: list[ReportArchiveResponse]
    total: int
    page: int
    limit: int
```

---

## 3. GraphState TypedDict

### 3.1 Core State

```python
# apps/hub-backend/graph/state.py
from typing import TypedDict, Annotated, Literal, Optional
from langgraph.graph import add_messages

class OperationStatus(TypedDict):
    """Status of a single tool operation."""
    system: str          # e.g., "salesforce", "sap", "workday", "jira", "local"
    tool_name: str       # e.g., "salesforce__create_account"
    operation: str       # e.g., "create", "update", "read", "list"
    success: bool
    error_message: Optional[str]

class NodeLogEntry(TypedDict):
    """Entry for node execution tracking (max 6: current + 5 recent)."""
    node: str
    started_at: str      # ISO timestamp
    completed_at: Optional[str]
    duration_ms: Optional[int]
    status: Literal["running", "completed", "failed", "timeout"]

class GraphState(TypedDict):
    """Complete state for tri-agent workflow."""
    
    # Message history
    messages: Annotated[list, add_messages]
    
    # Intent classification
    intent: Literal["read_report", "write_update", "mixed", "clarification_needed"]
    
    # Current agent tracking
    active_agent: str  # "data_gathering", "analysis", "report_compiler"
    
    # Tool execution results
    tool_outputs: list[dict]
    operation_statuses: list[OperationStatus]
    
    # Validation state
    validation_results: dict
    cross_system_dependencies_met: bool
    
    # Report generation
    markdown_report: Optional[str]
    pdf_bytes: Optional[bytes]
    report_metadata: Optional[dict]
    
    # Observability
    trace_id: str
    span_ids: list[str]
    node_execution_log: list[NodeLogEntry]  # FIFO, max 6
    
    # Retry management
    retry_count: int  # Max 3
```

### 3.2 Initial State Factory

```python
def create_initial_state(
    user_message: str,
    trace_id: str
) -> GraphState:
    """Create initial graph state for a new chat request."""
    return GraphState(
        messages=[{"role": "user", "content": user_message}],
        intent="read_report",  # Will be classified
        active_agent="",
        tool_outputs=[],
        operation_statuses=[],
        validation_results={},
        cross_system_dependencies_met=False,
        markdown_report=None,
        pdf_bytes=None,
        report_metadata=None,
        trace_id=trace_id,
        span_ids=[],
        node_execution_log=[],
        retry_count=0
    )
```

---

## 4. MCP Pool State

### 4.1 Connection Health

```python
# apps/hub-backend/mcp_clients/types.py
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

class ConnectionStatus(Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"
    DISABLED = "disabled"

@dataclass
class ServerHealth:
    """Health state for a single MCP server."""
    name: str
    status: ConnectionStatus
    tools_available: int = 0
    last_error: Optional[str] = None
    last_connected_at: Optional[datetime] = None
    reconnect_attempt: int = 0
    next_reconnect_at: Optional[datetime] = None
    
    @property
    def is_available(self) -> bool:
        return self.status == ConnectionStatus.CONNECTED

@dataclass
class ToolDefinition:
    """Definition of an MCP tool."""
    name: str
    server: str
    description: str
    input_schema: dict
    is_enabled: bool = True

@dataclass 
class PoolHealth:
    """Aggregate health of the MCP client pool."""
    servers: dict[str, ServerHealth] = field(default_factory=dict)
    
    @property
    def status(self) -> str:
        """Return 'ok' if all connected, 'degraded' if partial."""
        connected = sum(1 for s in self.servers.values() if s.is_available)
        total = len(self.servers)
        if connected == total:
            return "ok"
        elif connected > 0:
            return "degraded"
        return "down"
    
    @property
    def total_tools_available(self) -> int:
        return sum(s.tools_available for s in self.servers.values())
    
    @property
    def total_tools_expected(self) -> int:
        return 32  # Per MCP spec
```

---

## 5. API Response Types

### 5.1 Health Response

```python
class MCPServerStatus(BaseModel):
    connected: bool
    tools: int
    error: Optional[str] = None

class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "down"]
    mcp_servers: dict[str, MCPServerStatus]
    total_tools_available: int
    total_tools_expected: int = 32
```

### 5.2 SSE Event Types

```python
class SSEEventType(str, Enum):
    NODE_START = "node_start"
    NODE_END = "node_end"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    TOOL_ERROR = "tool_error"
    AGENT_MESSAGE = "agent_message"
    CLARIFICATION_NEEDED = "clarification_needed"
    MCP_WARNING = "mcp_warning"
    REPORT_READY = "report_ready"

class BaseSSEEvent(BaseModel):
    type: SSEEventType
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class NodeStartEvent(BaseSSEEvent):
    type: Literal[SSEEventType.NODE_START] = SSEEventType.NODE_START
    node: str

class ToolErrorEvent(BaseSSEEvent):
    type: Literal[SSEEventType.TOOL_ERROR] = SSEEventType.TOOL_ERROR
    tool: str
    error: str
    # Frontend displays as red-highlighted entry

class MCPWarningEvent(BaseSSEEvent):
    type: Literal[SSEEventType.MCP_WARNING] = SSEEventType.MCP_WARNING
    system: str
    message: str
    # Frontend displays as inline warning: "⚠️ {system} unavailable"
```

---

## 6. Retention & Cleanup

### 6.1 Cleanup Query

```sql
-- Run daily via scheduled job
DELETE FROM hub.report_archive
WHERE expires_at < NOW();
```

### 6.2 Cleanup Function

```python
async def cleanup_expired_reports(db: AsyncSession) -> int:
    """Delete expired reports and their PDF files. Returns count deleted."""
    # Get expired reports
    result = await db.execute(
        select(ReportArchive)
        .where(ReportArchive.expires_at < func.now())
    )
    expired = result.scalars().all()
    
    # Delete PDF files
    for report in expired:
        Path(report.pdf_path).unlink(missing_ok=True)
    
    # Delete database records
    await db.execute(
        delete(ReportArchive)
        .where(ReportArchive.expires_at < func.now())
    )
    await db.commit()
    
    return len(expired)
```
