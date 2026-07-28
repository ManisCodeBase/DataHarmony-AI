"""Materials CRUD router for SAP ERP API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Material
from schemas import MaterialCreate, MaterialUpdate, MaterialResponse, PaginatedResponse

router = APIRouter(prefix="/materials", tags=["Materials"])


def generate_material_id() -> str:
    return f"MAT-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_materials(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Material)
    count_query = select(func.count(Material.id))

    if category:
        query = query.where(Material.category == category)
        count_query = count_query.where(Material.category == category)

    if search:
        search_filter = Material.description.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Material.created_at.desc())
    result = await db.execute(query)
    materials = result.scalars().all()

    return PaginatedResponse(
        items=[MaterialResponse.model_validate(m) for m in materials],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{material_id}", response_model=MaterialResponse)
async def get_material(
    material_id: str,
    db: AsyncSession = Depends(get_db),
) -> MaterialResponse:
    result = await db.execute(select(Material).where(Material.id == material_id))
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(status_code=404, detail=f"Material {material_id} not found")

    return MaterialResponse.model_validate(material)


@router.post("", response_model=MaterialResponse, status_code=201)
async def create_material(
    material_data: MaterialCreate,
    db: AsyncSession = Depends(get_db),
) -> MaterialResponse:
    material = Material(
        id=generate_material_id(),
        **material_data.model_dump(),
    )
    db.add(material)
    await db.commit()
    await db.refresh(material)

    return MaterialResponse.model_validate(material)


@router.put("/{material_id}", response_model=MaterialResponse)
async def update_material(
    material_id: str,
    material_data: MaterialUpdate,
    db: AsyncSession = Depends(get_db),
) -> MaterialResponse:
    result = await db.execute(select(Material).where(Material.id == material_id))
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(status_code=404, detail=f"Material {material_id} not found")

    update_data = material_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(material, field, value)

    await db.commit()
    await db.refresh(material)

    return MaterialResponse.model_validate(material)


@router.delete("/{material_id}", status_code=204)
async def delete_material(
    material_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Material).where(Material.id == material_id))
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(status_code=404, detail=f"Material {material_id} not found")

    await db.delete(material)
    await db.commit()
