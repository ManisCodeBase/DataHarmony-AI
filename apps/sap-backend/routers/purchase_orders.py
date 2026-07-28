"""Purchase Orders CRUD router for SAP ERP API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import PurchaseOrder
from schemas import PurchaseOrderCreate, PurchaseOrderUpdate, PurchaseOrderResponse, PaginatedResponse

router = APIRouter(prefix="/purchase-orders", tags=["Purchase Orders"])


def generate_po_id() -> str:
    return f"PO-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_purchase_orders(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    vendor_id: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(PurchaseOrder)
    count_query = select(func.count(PurchaseOrder.id))

    if vendor_id:
        query = query.where(PurchaseOrder.vendor_id == vendor_id)
        count_query = count_query.where(PurchaseOrder.vendor_id == vendor_id)

    if status:
        query = query.where(PurchaseOrder.status == status)
        count_query = count_query.where(PurchaseOrder.status == status)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(PurchaseOrder.created_at.desc())
    result = await db.execute(query)
    orders = result.scalars().all()

    return PaginatedResponse(
        items=[PurchaseOrderResponse.model_validate(o) for o in orders],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{po_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(
    po_id: str,
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderResponse:
    result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == po_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail=f"Purchase Order {po_id} not found")

    return PurchaseOrderResponse.model_validate(order)


@router.post("", response_model=PurchaseOrderResponse, status_code=201)
async def create_purchase_order(
    po_data: PurchaseOrderCreate,
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderResponse:
    order = PurchaseOrder(
        id=generate_po_id(),
        **po_data.model_dump(),
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)

    return PurchaseOrderResponse.model_validate(order)


@router.put("/{po_id}", response_model=PurchaseOrderResponse)
async def update_purchase_order(
    po_id: str,
    po_data: PurchaseOrderUpdate,
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderResponse:
    result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == po_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail=f"Purchase Order {po_id} not found")

    update_data = po_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)

    await db.commit()
    await db.refresh(order)

    return PurchaseOrderResponse.model_validate(order)


@router.delete("/{po_id}", status_code=204)
async def delete_purchase_order(
    po_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == po_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail=f"Purchase Order {po_id} not found")

    await db.delete(order)
    await db.commit()
