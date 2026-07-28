"""Vendors CRUD router for SAP ERP API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Vendor
from schemas import VendorCreate, VendorUpdate, VendorResponse, PaginatedResponse

router = APIRouter(prefix="/vendors", tags=["Vendors"])


def generate_vendor_id() -> str:
    return f"VEN-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_vendors(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    country: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Vendor)
    count_query = select(func.count(Vendor.id))

    if country:
        query = query.where(Vendor.country == country)
        count_query = count_query.where(Vendor.country == country)

    if search:
        search_filter = Vendor.name.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Vendor.created_at.desc())
    result = await db.execute(query)
    vendors = result.scalars().all()

    return PaginatedResponse(
        items=[VendorResponse.model_validate(v) for v in vendors],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: str,
    db: AsyncSession = Depends(get_db),
) -> VendorResponse:
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    vendor = result.scalar_one_or_none()

    if not vendor:
        raise HTTPException(status_code=404, detail=f"Vendor {vendor_id} not found")

    return VendorResponse.model_validate(vendor)


@router.post("", response_model=VendorResponse, status_code=201)
async def create_vendor(
    vendor_data: VendorCreate,
    db: AsyncSession = Depends(get_db),
) -> VendorResponse:
    vendor = Vendor(
        id=generate_vendor_id(),
        **vendor_data.model_dump(),
    )
    db.add(vendor)
    await db.commit()
    await db.refresh(vendor)

    return VendorResponse.model_validate(vendor)


@router.put("/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: str,
    vendor_data: VendorUpdate,
    db: AsyncSession = Depends(get_db),
) -> VendorResponse:
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    vendor = result.scalar_one_or_none()

    if not vendor:
        raise HTTPException(status_code=404, detail=f"Vendor {vendor_id} not found")

    update_data = vendor_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(vendor, field, value)

    await db.commit()
    await db.refresh(vendor)

    return VendorResponse.model_validate(vendor)


@router.delete("/{vendor_id}", status_code=204)
async def delete_vendor(
    vendor_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    vendor = result.scalar_one_or_none()

    if not vendor:
        raise HTTPException(status_code=404, detail=f"Vendor {vendor_id} not found")

    await db.delete(vendor)
    await db.commit()
