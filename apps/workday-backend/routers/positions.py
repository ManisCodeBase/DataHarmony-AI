"""Position CRUD router for Workday HCM API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Position
from schemas import PositionCreate, PositionUpdate, PositionResponse, PaginatedResponse

router = APIRouter(prefix="/positions", tags=["Positions"])


def generate_position_id() -> str:
    return f"POS-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_positions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    department_id: Optional[str] = None,
    is_open: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Position)
    count_query = select(func.count(Position.id))

    if department_id:
        query = query.where(Position.department_id == department_id)
        count_query = count_query.where(Position.department_id == department_id)

    if is_open is not None:
        query = query.where(Position.is_open == is_open)
        count_query = count_query.where(Position.is_open == is_open)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Position.created_at.desc())
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[PositionResponse.model_validate(p) for p in items],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{position_id}", response_model=PositionResponse)
async def get_position(
    position_id: str,
    db: AsyncSession = Depends(get_db),
) -> PositionResponse:
    result = await db.execute(select(Position).where(Position.id == position_id))
    position = result.scalar_one_or_none()
    if not position:
        raise HTTPException(status_code=404, detail=f"Position {position_id} not found")
    return PositionResponse.model_validate(position)


@router.post("", response_model=PositionResponse, status_code=201)
async def create_position(
    data: PositionCreate,
    db: AsyncSession = Depends(get_db),
) -> PositionResponse:
    position = Position(id=generate_position_id(), **data.model_dump())
    db.add(position)
    await db.commit()
    await db.refresh(position)
    return PositionResponse.model_validate(position)


@router.put("/{position_id}", response_model=PositionResponse)
async def update_position(
    position_id: str,
    data: PositionUpdate,
    db: AsyncSession = Depends(get_db),
) -> PositionResponse:
    result = await db.execute(select(Position).where(Position.id == position_id))
    position = result.scalar_one_or_none()
    if not position:
        raise HTTPException(status_code=404, detail=f"Position {position_id} not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(position, field, value)

    await db.commit()
    await db.refresh(position)
    return PositionResponse.model_validate(position)


@router.delete("/{position_id}", status_code=204)
async def delete_position(
    position_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Position).where(Position.id == position_id))
    position = result.scalar_one_or_none()
    if not position:
        raise HTTPException(status_code=404, detail=f"Position {position_id} not found")
    await db.delete(position)
    await db.commit()
