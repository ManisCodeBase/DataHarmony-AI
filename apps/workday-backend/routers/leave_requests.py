"""Leave Request CRUD router for Workday HCM API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import LeaveRequest
from schemas import LeaveRequestCreate, LeaveRequestUpdate, LeaveRequestResponse, PaginatedResponse

router = APIRouter(prefix="/leave-requests", tags=["Leave Requests"])


def generate_leave_request_id() -> str:
    return f"LR-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_leave_requests(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    employee_id: Optional[str] = None,
    status: Optional[str] = None,
    leave_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(LeaveRequest)
    count_query = select(func.count(LeaveRequest.id))

    if employee_id:
        query = query.where(LeaveRequest.employee_id == employee_id)
        count_query = count_query.where(LeaveRequest.employee_id == employee_id)

    if status:
        query = query.where(LeaveRequest.status == status)
        count_query = count_query.where(LeaveRequest.status == status)

    if leave_type:
        query = query.where(LeaveRequest.leave_type == leave_type)
        count_query = count_query.where(LeaveRequest.leave_type == leave_type)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(LeaveRequest.created_at.desc())
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[LeaveRequestResponse.model_validate(lr) for lr in items],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{leave_request_id}", response_model=LeaveRequestResponse)
async def get_leave_request(
    leave_request_id: str,
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == leave_request_id))
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404, detail=f"Leave request {leave_request_id} not found")
    return LeaveRequestResponse.model_validate(lr)


@router.post("", response_model=LeaveRequestResponse, status_code=201)
async def create_leave_request(
    data: LeaveRequestCreate,
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    lr = LeaveRequest(id=generate_leave_request_id(), **data.model_dump())
    db.add(lr)
    await db.commit()
    await db.refresh(lr)
    return LeaveRequestResponse.model_validate(lr)


@router.put("/{leave_request_id}", response_model=LeaveRequestResponse)
async def update_leave_request(
    leave_request_id: str,
    data: LeaveRequestUpdate,
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == leave_request_id))
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404, detail=f"Leave request {leave_request_id} not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(lr, field, value)

    await db.commit()
    await db.refresh(lr)
    return LeaveRequestResponse.model_validate(lr)


@router.delete("/{leave_request_id}", status_code=204)
async def delete_leave_request(
    leave_request_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == leave_request_id))
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404, detail=f"Leave request {leave_request_id} not found")
    await db.delete(lr)
    await db.commit()
