"""SQLAlchemy models for Salesforce simulation."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Account(Base):
    """Account model representing companies in CRM."""
    
    __tablename__ = "accounts"
    __table_args__ = {"schema": "salesforce"}
    
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(String(100))
    website: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    billing_city: Mapped[Optional[str]] = mapped_column(String(100))
    billing_country: Mapped[Optional[str]] = mapped_column(String(100))
    annual_revenue: Mapped[Optional[float]] = mapped_column(Float)
    employee_count: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    contacts: Mapped[list["Contact"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="account", cascade="all, delete-orphan")


class Contact(Base):
    """Contact model representing people linked to accounts."""
    
    __tablename__ = "contacts"
    __table_args__ = {"schema": "salesforce"}
    
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    account_id: Mapped[str] = mapped_column(String(20), ForeignKey("salesforce.accounts.id"), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    title: Mapped[Optional[str]] = mapped_column(String(100))
    department: Mapped[Optional[str]] = mapped_column(String(100))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    account: Mapped["Account"] = relationship(back_populates="contacts")


class PipelineStage(Base):
    """Pipeline stage reference data."""
    
    __tablename__ = "pipeline_stages"
    __table_args__ = {"schema": "salesforce"}
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    probability: Mapped[int] = mapped_column(Integer, default=0)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    
    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="stage")


class Opportunity(Base):
    """Opportunity model representing sales deals."""
    
    __tablename__ = "opportunities"
    __table_args__ = {"schema": "salesforce"}
    
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    account_id: Mapped[str] = mapped_column(String(20), ForeignKey("salesforce.accounts.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    stage_id: Mapped[int] = mapped_column(Integer, ForeignKey("salesforce.pipeline_stages.id"), nullable=False)
    amount: Mapped[Optional[float]] = mapped_column(Float)
    close_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    probability: Mapped[Optional[int]] = mapped_column(Integer)
    description: Mapped[Optional[str]] = mapped_column(Text)
    owner: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    account: Mapped["Account"] = relationship(back_populates="opportunities")
    stage: Mapped["PipelineStage"] = relationship(back_populates="opportunities")
    activities: Mapped[list["Activity"]] = relationship(back_populates="opportunity", cascade="all, delete-orphan")


class Activity(Base):
    """Activity model representing call/meeting logs."""
    
    __tablename__ = "activities"
    __table_args__ = {"schema": "salesforce"}
    
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    opportunity_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("salesforce.opportunities.id"))
    contact_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("salesforce.contacts.id"))
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # call, email, meeting, note
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    activity_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    owner: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    opportunity: Mapped[Optional["Opportunity"]] = relationship(back_populates="activities")
