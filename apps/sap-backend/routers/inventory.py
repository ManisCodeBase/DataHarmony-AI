"""Inventory CRUD router for SAP ERP API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Inventory
from schemas import InventoryCreate, InventoryUpdate, InventoryResponse, PaginatedResponse

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def generate_inventory_id() -> str:
    return f"INV-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_inventory(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    material_id: Optional[str] = None,
    warehouse: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Inventory)
    count_query = select(func.count(Inventory.id))

    if material_id:
        query = query.where(Inventory.material_id == material_id)
        count_query = count_query.where(Inventory.material_id == material_id)

    if warehouse:
        query = query.where(Inventory.warehouse == warehouse)
        count_query = count_query.where(Inventory.warehouse == warehouse)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Inventory.updated_at.desc())
    result = await db.execute(query)
    records = result.scalars().all()

    return PaginatedResponse(
        items=[InventoryResponse.model_validate(r) for r in records],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{inventory_id}", response_model=InventoryResponse)
async def get_inventory(
    inventory_id: str,
    db: AsyncSession = Depends(get_db),
) -> InventoryResponse:
    result = await db.execute(select(Inventory).where(Inventory.id == inventory_id))
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(status_code=404, detail=f"Inventory record {inventory_id} not found")

    return InventoryResponse.model_validate(record)


@router.post("", response_model=InventoryResponse, status_code=201)
async def create_inventory(
    inventory_data: InventoryCreate,
    db: AsyncSession = Depends(get_db),
) -> InventoryResponse:
    record = Inventory(
        id=generate_inventory_id(),
        **inventory_data.model_dump(),
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    return InventoryResponse.model_validate(record)


@router.put("/{inventory_id}", response_model=InventoryResponse)
async def update_inventory(
    inventory_id: str,
    inventory_data: InventoryUpdate,
    db: AsyncSession = Depends(get_db),
) -> InventoryResponse:
    result = await db.execute(select(Inventory).where(Inventory.id == inventory_id))
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(status_code=404, detail=f"Inventory record {inventory_id} not found")

    update_data = inventory_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(record, field, value)

    await db.commit()
    await db.refresh(record)

    return InventoryResponse.model_validate(record)


@router.delete("/{inventory_id}", status_code=204)
async def delete_inventory(
    inventory_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Inventory).where(Inventory.id == inventory_id))
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(status_code=404, detail=f"Inventory record {inventory_id} not found")

    await db.delete(record)
    await db.commit()
