"""Report archival — saves PDF to filesystem and metadata to database."""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import ReportArchive
from settings import settings

logger = logging.getLogger(__name__)


class ReportArchiver:
    """Archives generated PDF reports with 30-day retention."""

    def __init__(self, reports_dir: Path = Path(settings.reports_dir)) -> None:
        self.reports_dir = reports_dir
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    async def archive(
        self,
        db: AsyncSession,
        pdf_bytes: bytes,
        filename: str,
        intent: str,
        trace_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> ReportArchive:
        """Save PDF file and insert DB record. Returns the archive record."""
        file_path = self.reports_dir / filename
        file_path.write_bytes(pdf_bytes)

        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.report_retention_days
        )
        record = ReportArchive(
            id=uuid.uuid4(),
            filename=filename,
            intent=intent,
            trace_id=trace_id,
            pdf_path=str(file_path),
            file_size_bytes=len(pdf_bytes),
            metadata_=metadata or {},
            expires_at=expires_at,
        )
        db.add(record)
        await db.commit()
        await db.refresh(record)
        logger.info("Archived report: %s (id=%s)", filename, record.id)
        return record

    @staticmethod
    def get_download_url(report_id: str | uuid.UUID) -> str:
        return f"/api/reports/{report_id}/download"

    async def get_pdf_bytes(self, record: ReportArchive) -> bytes | None:
        """Read PDF bytes from filesystem."""
        path = Path(record.pdf_path)
        if not path.exists():
            logger.warning("PDF file not found: %s", record.pdf_path)
            return None
        return path.read_bytes()
