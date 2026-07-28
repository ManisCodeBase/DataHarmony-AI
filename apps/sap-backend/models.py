"""SQLAlchemy models for SAP ERP simulation."""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Float, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Vendor(Base):
    __tablename__ = "vendors"
    __table_args__ = {"schema": "sap"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    contact_name: Mapped[Optional[str]] = mapped_column(String(200))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    country: Mapped[Optional[str]] = mapped_column(String(100))
    city: Mapped[Optional[str]] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    payment_terms: Mapped[Optional[str]] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(back_populates="vendor")


class CostCenter(Base):
    __tablename__ = "cost_centers"
    __table_args__ = {"schema": "sap"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(100))
    budget: Mapped[Optional[float]] = mapped_column(Float)
    spent: Mapped[float] = mapped_column(Float, default=0.0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Material(Base):
    __tablename__ = "materials"
    __table_args__ = {"schema": "sap"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    material_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    unit_of_measure: Mapped[str] = mapped_column(String(20), default="EA")
    standard_price: Mapped[Optional[float]] = mapped_column(Float)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    inventory: Mapped[list["Inventory"]] = relationship(back_populates="material")


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = {"schema": "sap"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    material_id: Mapped[str] = mapped_column(String(20), ForeignKey("sap.materials.id"), nullable=False)
    warehouse: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity_on_hand: Mapped[float] = mapped_column(Float, default=0.0)
    quantity_reserved: Mapped[float] = mapped_column(Float, default=0.0)
    reorder_point: Mapped[Optional[float]] = mapped_column(Float)
    last_movement_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    material: Mapped["Material"] = relationship(back_populates="inventory")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = {"schema": "sap"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    po_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    vendor_id: Mapped[str] = mapped_column(String(20), ForeignKey("sap.vendors.id"), nullable=False)
    cost_center_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("sap.cost_centers.id"))
    status: Mapped[str] = mapped_column(String(50), default="draft")
    total_amount: Mapped[Optional[float]] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    order_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expected_delivery: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vendor: Mapped["Vendor"] = relationship(back_populates="purchase_orders")
