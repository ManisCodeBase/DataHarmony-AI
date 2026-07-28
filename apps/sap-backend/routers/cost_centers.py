"""Cost Centers CRUD router for SAP ERP API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import CostCenter
from schemas import CostCenterCreate, CostCenterUpdate, CostCenterResponse, PaginatedResponse

router = APIRouter(prefix="/cost-centers", tags=["Cost Centers"])


def generate_cost_center_id() -> str:
    return f"CC-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_cost_centers(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    department: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(CostCenter)
    count_query = select(func.count(CostCenter.id))

    if department:
        query = query.where(CostCenter.department == department)
        count_query = count_query.where(CostCenter.department == department)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(CostCenter.created_at.desc())
    result = await db.execute(query)
    centers = result.scalars().all()

    return PaginatedResponse(
        items=[CostCenterResponse.model_validate(c) for c in centers],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{cc_id}", response_model=CostCenterResponse)
async def get_cost_center(
    cc_id: str,
    db: AsyncSession = Depends(get_db),
) -> CostCenterResponse:
    result = await db.execute(select(CostCenter).where(CostCenter.id == cc_id))
    center = result.scalar_one_or_none()

    if not center:
        raise HTTPException(status_code=404, detail=f"Cost Center {cc_id} not found")

    return CostCenterResponse.model_validate(center)


@router.post("", response_model=CostCenterResponse, status_code=201)
async def create_cost_center(
    cc_data: CostCenterCreate,
    db: AsyncSession = Depends(get_db),
) -> CostCenterResponse:
    center = CostCenter(
        id=generate_cost_center_id(),
        **cc_data.model_dump(),
    )
    db.add(center)
    await db.commit()
    await db.refresh(center)

    return CostCenterResponse.model_validate(center)


@router.put("/{cc_id}", response_model=CostCenterResponse)
async def update_cost_center(
    cc_id: str,
    cc_data: CostCenterUpdate,
    db: AsyncSession = Depends(get_db),
) -> CostCenterResponse:
    result = await db.execute(select(CostCenter).where(CostCenter.id == cc_id))
    center = result.scalar_one_or_none()

    if not center:
        raise HTTPException(status_code=404, detail=f"Cost Center {cc_id} not found")

    update_data = cc_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(center, field, value)

    await db.commit()
    await db.refresh(center)

    return CostCenterResponse.model_validate(center)


@router.delete("/{cc_id}", status_code=204)
async def delete_cost_center(
    cc_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(CostCenter).where(CostCenter.id == cc_id))
    center = result.scalar_one_or_none()

    if not center:
        raise HTTPException(status_code=404, detail=f"Cost Center {cc_id} not found")

    await db.delete(center)
    await db.commit()
