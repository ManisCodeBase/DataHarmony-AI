"""Pydantic schemas for SAP ERP simulation API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# ─── Vendor Schemas ───────────────────────────────────────────────────────────

class VendorBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    contact_name: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    country: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    is_active: bool = True
    payment_terms: Optional[str] = Field(None, max_length=50)


class VendorCreate(VendorBase):
    pass


class VendorUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    contact_name: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    country: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    payment_terms: Optional[str] = Field(None, max_length=50)


class VendorResponse(VendorBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── CostCenter Schemas ───────────────────────────────────────────────────────

class CostCenterBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=200)
    department: Optional[str] = Field(None, max_length=100)
    budget: Optional[float] = None
    spent: float = 0.0
    is_active: bool = True


class CostCenterCreate(CostCenterBase):
    pass


class CostCenterUpdate(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=20)
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    department: Optional[str] = Field(None, max_length=100)
    budget: Optional[float] = None
    spent: Optional[float] = None
    is_active: Optional[bool] = None


class CostCenterResponse(CostCenterBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── Material Schemas ─────────────────────────────────────────────────────────

class MaterialBase(BaseModel):
    material_number: str = Field(..., min_length=1, max_length=50)
    description: str = Field(..., min_length=1, max_length=500)
    category: Optional[str] = Field(None, max_length=100)
    unit_of_measure: str = Field("EA", max_length=20)
    standard_price: Optional[float] = None
    weight_kg: Optional[float] = None
    is_active: bool = True


class MaterialCreate(MaterialBase):
    pass


class MaterialUpdate(BaseModel):
    material_number: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, min_length=1, max_length=500)
    category: Optional[str] = Field(None, max_length=100)
    unit_of_measure: Optional[str] = Field(None, max_length=20)
    standard_price: Optional[float] = None
    weight_kg: Optional[float] = None
    is_active: Optional[bool] = None


class MaterialResponse(MaterialBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── Inventory Schemas ────────────────────────────────────────────────────────

class InventoryBase(BaseModel):
    material_id: str
    warehouse: str = Field(..., min_length=1, max_length=100)
    quantity_on_hand: float = 0.0
    quantity_reserved: float = 0.0
    reorder_point: Optional[float] = None
    last_movement_date: Optional[datetime] = None


class InventoryCreate(InventoryBase):
    pass


class InventoryUpdate(BaseModel):
    warehouse: Optional[str] = Field(None, min_length=1, max_length=100)
    quantity_on_hand: Optional[float] = None
    quantity_reserved: Optional[float] = None
    reorder_point: Optional[float] = None
    last_movement_date: Optional[datetime] = None


class InventoryResponse(InventoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    updated_at: datetime


# ─── PurchaseOrder Schemas ────────────────────────────────────────────────────

class PurchaseOrderBase(BaseModel):
    po_number: str = Field(..., min_length=1, max_length=50)
    vendor_id: str
    cost_center_id: Optional[str] = None
    status: str = Field("draft", max_length=50)
    total_amount: Optional[float] = None
    currency: str = Field("USD", max_length=10)
    order_date: datetime
    expected_delivery: Optional[datetime] = None
    notes: Optional[str] = None


class PurchaseOrderCreate(PurchaseOrderBase):
    pass


class PurchaseOrderUpdate(BaseModel):
    po_number: Optional[str] = Field(None, min_length=1, max_length=50)
    vendor_id: Optional[str] = None
    cost_center_id: Optional[str] = None
    status: Optional[str] = Field(None, max_length=50)
    total_amount: Optional[float] = None
    currency: Optional[str] = Field(None, max_length=10)
    order_date: Optional[datetime] = None
    expected_delivery: Optional[datetime] = None
    notes: Optional[str] = None


class PurchaseOrderResponse(PurchaseOrderBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── Pagination ───────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    size: int
    pages: int
