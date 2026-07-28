"""Cleanup endpoint — purges expired reports AND LangGraph checkpoints.

Triggered manually via DELETE /api/maintenance/cleanup or on a cron schedule.

What is purged:
  - hub.report_archive          rows where expires_at < NOW()  (feature 004, unchanged)
  - hub.langgraph_checkpoints   rows where created_at < NOW() - 30 days
  - hub.langgraph_checkpoint_writes / _blobs (cascade via thread_id JOIN)
  - hub.conversations           rows where last_activity < NOW() - 30 days
  - hub.pending_approvals       rows where expires_at < NOW() - 1 day (safety flush)
"""

import logging
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text as sql_text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from report.cleanup import cleanup_expired_reports
from settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Maintenance"])


async def _cleanup_checkpoints(db: AsyncSession) -> dict[str, int]:
    """Purge LangGraph checkpoint tables and related hub tables older than 30 days.

    Returns a dict of table → rows deleted for the response body.
    """
    counts: dict[str, int] = {}

    # Collect thread_ids that are too old before deleting (for cascade)
    old_threads_result = await db.execute(
        sql_text(
            "SELECT DISTINCT thread_id FROM hub.langgraph_checkpoints "
            "WHERE created_at < NOW() - INTERVAL '30 days'"
        )
    )
    old_thread_ids = [str(r[0]) for r in old_threads_result.fetchall()]

    if old_thread_ids:
        # Delete blobs and writes first (FK-like constraint on checkpoint tables)
        for table in ("langgraph_checkpoint_blobs", "langgraph_checkpoint_writes"):
            result = await db.execute(
                sql_text(
                    f"DELETE FROM hub.{table} WHERE thread_id = ANY(:ids)"
                ),
                {"ids": old_thread_ids},
            )
            counts[table] = result.rowcount

        result = await db.execute(
            sql_text(
                "DELETE FROM hub.langgraph_checkpoints "
                "WHERE thread_id = ANY(:ids)"
            ),
            {"ids": old_thread_ids},
        )
        counts["langgraph_checkpoints"] = result.rowcount

    # Conversations older than 30 days
    result = await db.execute(
        sql_text(
            "DELETE FROM hub.conversations "
            "WHERE last_activity < NOW() - INTERVAL '30 days'"
        )
    )
    counts["conversations"] = result.rowcount

    # Stale pending_approvals (safety flush: anything expired > 1 day ago)
    result = await db.execute(
        sql_text(
            "DELETE FROM hub.pending_approvals "
            "WHERE expires_at < NOW() - INTERVAL '1 day'"
        )
    )
    counts["pending_approvals"] = result.rowcount

    await db.commit()
    return counts


@router.delete("/maintenance/cleanup")
async def trigger_cleanup(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Delete all expired reports and stale checkpoints/conversations.

    Safe to call repeatedly — all deletes are idempotent WHERE-clause deletes.
    """
    # Feature 004: purge expired reports
    deleted_reports = await cleanup_expired_reports(db)

    response: dict[str, Any] = {
        "deleted_reports": deleted_reports,
        "message": f"Deleted {deleted_reports} expired reports.",
    }

    # Feature 006: purge checkpoint data (only when memory is active)
    if settings.hub_mode_at_least("v6_memory"):
        try:
            checkpoint_counts = await _cleanup_checkpoints(db)
            response["deleted_checkpoints"] = checkpoint_counts
            total_checkpoint_rows = sum(checkpoint_counts.values())
            response["message"] += (
                f" Purged {total_checkpoint_rows} checkpoint/conversation rows."
            )
            logger.info("Cleanup complete: %s", checkpoint_counts)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Checkpoint cleanup failed: %s", exc)
            response["checkpoint_cleanup_error"] = str(exc)

    return response

