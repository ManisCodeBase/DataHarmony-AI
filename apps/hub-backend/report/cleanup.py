"""Cleanup job — deletes reports older than the retention period."""

import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from models import ReportArchive

logger = logging.getLogger(__name__)


async def cleanup_expired_reports(db: AsyncSession) -> int:
    """Delete expired reports from the filesystem and database."""
    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(ReportArchive).where(ReportArchive.expires_at < now)
    )
    expired = result.scalars().all()

    deleted_count = 0
    for record in expired:
        path = Path(record.pdf_path)
        if path.exists():
            try:
                path.unlink()
                logger.info("Deleted expired PDF: %s", record.pdf_path)
            except OSError as exc:
                logger.warning("Could not delete PDF %s: %s", record.pdf_path, exc)

        await db.delete(record)
        deleted_count += 1

    await db.commit()
    logger.info("Cleanup complete: %d expired reports deleted", deleted_count)
    return deleted_count
