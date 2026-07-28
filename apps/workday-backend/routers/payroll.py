"""Payroll Record CRUD router for Workday HCM API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import PayrollRecord
from schemas import PayrollRecordCreate, PayrollRecordUpdate, PayrollRecordResponse, PaginatedResponse

router = APIRouter(prefix="/payroll-records", tags=["Payroll"])


def generate_payroll_id() -> str:
    return f"PAY-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_payroll_records(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    employee_id: Optional[str] = None,
    pay_period: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(PayrollRecord)
    count_query = select(func.count(PayrollRecord.id))

    if employee_id:
        query = query.where(PayrollRecord.employee_id == employee_id)
        count_query = count_query.where(PayrollRecord.employee_id == employee_id)

    if pay_period:
        query = query.where(PayrollRecord.pay_period == pay_period)
        count_query = count_query.where(PayrollRecord.pay_period == pay_period)

    if status:
        query = query.where(PayrollRecord.status == status)
        count_query = count_query.where(PayrollRecord.status == status)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(PayrollRecord.created_at.desc())
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[PayrollRecordResponse.model_validate(p) for p in items],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{payroll_id}", response_model=PayrollRecordResponse)
async def get_payroll_record(
    payroll_id: str,
    db: AsyncSession = Depends(get_db),
) -> PayrollRecordResponse:
    result = await db.execute(select(PayrollRecord).where(PayrollRecord.id == payroll_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail=f"Payroll record {payroll_id} not found")
    return PayrollRecordResponse.model_validate(record)


@router.post("", response_model=PayrollRecordResponse, status_code=201)
async def create_payroll_record(
    data: PayrollRecordCreate,
    db: AsyncSession = Depends(get_db),
) -> PayrollRecordResponse:
    record = PayrollRecord(id=generate_payroll_id(), **data.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return PayrollRecordResponse.model_validate(record)


@router.put("/{payroll_id}", response_model=PayrollRecordResponse)
async def update_payroll_record(
    payroll_id: str,
    data: PayrollRecordUpdate,
    db: AsyncSession = Depends(get_db),
) -> PayrollRecordResponse:
    result = await db.execute(select(PayrollRecord).where(PayrollRecord.id == payroll_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail=f"Payroll record {payroll_id} not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(record, field, value)

    await db.commit()
    await db.refresh(record)
    return PayrollRecordResponse.model_validate(record)


@router.delete("/{payroll_id}", status_code=204)
async def delete_payroll_record(
    payroll_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(PayrollRecord).where(PayrollRecord.id == payroll_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail=f"Payroll record {payroll_id} not found")
    await db.delete(record)
    await db.commit()
