"""Report archive listing and PDF download endpoints."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import ReportArchive
from report.archive import ReportArchiver
from schemas import ReportArchiveResponse, ReportListResponse

router = APIRouter(tags=["Reports"])
archiver = ReportArchiver()


def _to_response(record: ReportArchive) -> ReportArchiveResponse:
    return ReportArchiveResponse(
        id=record.id,
        filename=record.filename,
        intent=record.intent,
        trace_id=record.trace_id,
        file_size_bytes=record.file_size_bytes,
        metadata=record.metadata_ or {},
        created_at=record.created_at,
        expires_at=record.expires_at,
        download_url=ReportArchiver.get_download_url(record.id),
    )


@router.get("/reports", response_model=ReportListResponse)
async def list_reports(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> ReportListResponse:
    """List archived reports with pagination."""
    offset = (page - 1) * limit

    count_result = await db.execute(select(func.count(ReportArchive.id)))
    total = count_result.scalar_one()

    result = await db.execute(
        select(ReportArchive)
        .order_by(ReportArchive.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    records = result.scalars().all()

    return ReportListResponse(
        reports=[_to_response(r) for r in records],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Download a PDF report by ID."""
    result = await db.execute(
        select(ReportArchive).where(ReportArchive.id == report_id)
    )
    record = result.scalar_one_or_none()

    if record is None:
        raise HTTPException(status_code=404, detail="Report not found")

    pdf_bytes = await archiver.get_pdf_bytes(record)
    if pdf_bytes is None:
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{record.filename}"',
        },
    )
