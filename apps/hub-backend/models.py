"""SQLAlchemy ORM models for the Hub backend (hub schema)."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class ReportArchive(Base):
    """Archived PDF reports with 30-day retention."""

    __tablename__ = "report_archive"
    __table_args__ = {"schema": "hub"}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    intent: Mapped[str] = mapped_column(String(50), nullable=False)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    pdf_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    def __repr__(self) -> str:
        return f"<ReportArchive id={self.id} filename={self.filename}>"


class Conversation(Base):
    """Denormalized thread index for fast /api/conversations listing.

    One row per thread_id. Updated on every turn via an upsert hook.
    Populated in T103 (Wave 1 — Persistent Memory).
    See data-model.md §1.2.
    """

    __tablename__ = "conversations"
    __table_args__ = {"schema": "hub"}

    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    turn_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_activity: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    session_hint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Non-null while an approval interrupt is active for this thread.
    # Used for health-display purposes; actual timeout enforcement uses pending_approvals.
    pending_approval_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self) -> str:
        return f"<Conversation thread_id={self.thread_id} turns={self.turn_count}>"


class PendingApproval(Base):
    """Lightweight side-table for write-approval timeout sweeper.

    The sweeper queries this table by the indexed expires_at column to find
    stale approvals — avoids scanning checkpoint JSONB blobs.
    See data-model.md §1.3.

    Lifecycle:
      INSERT  — write_approval_gate fires interrupt()
      DELETE  — resume endpoint resolves the approval (any decision)
      SWEPT   — background sweeper auto-rejects after APPROVAL_TIMEOUT_MIN
    """

    __tablename__ = "pending_approvals"
    __table_args__ = {"schema": "hub"}

    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True
    )
    checkpoint_id: Mapped[str] = mapped_column(
        String(256), primary_key=True,
        comment="Used for optimistic concurrency guard in resume endpoint."
    )
    tool_name: Mapped[str] = mapped_column(String(120), nullable=False)
    system: Mapped[str] = mapped_column(String(32), nullable=False)
    operation: Mapped[str] = mapped_column(String(16), nullable=False)
    proposed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        comment="proposed_at + APPROVAL_TIMEOUT_MIN. Indexed for sweeper."
    )

    def __repr__(self) -> str:
        return (
            f"<PendingApproval thread={self.thread_id} "
            f"tool={self.tool_name} expires={self.expires_at}>"
        )
