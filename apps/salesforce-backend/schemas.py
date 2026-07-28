"""Pydantic schemas for Salesforce simulation API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# Account Schemas
class AccountBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    industry: Optional[str] = Field(None, max_length=100)
    website: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    billing_city: Optional[str] = Field(None, max_length=100)
    billing_country: Optional[str] = Field(None, max_length=100)
    annual_revenue: Optional[float] = None
    employee_count: Optional[int] = None


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    industry: Optional[str] = Field(None, max_length=100)
    website: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    billing_city: Optional[str] = Field(None, max_length=100)
    billing_country: Optional[str] = Field(None, max_length=100)
    annual_revenue: Optional[float] = None
    employee_count: Optional[int] = None


class AccountResponse(AccountBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime
    updated_at: datetime


# Contact Schemas
class ContactBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    title: Optional[str] = Field(None, max_length=100)
    department: Optional[str] = Field(None, max_length=100)
    is_primary: bool = False


class ContactCreate(ContactBase):
    account_id: str


class ContactUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    title: Optional[str] = Field(None, max_length=100)
    department: Optional[str] = Field(None, max_length=100)
    is_primary: Optional[bool] = None


class ContactResponse(ContactBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    account_id: str
    created_at: datetime
    updated_at: datetime


# Pipeline Stage Schemas
class PipelineStageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    probability: int
    sort_order: int


# Opportunity Schemas
class OpportunityBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    stage_id: int
    amount: Optional[float] = None
    close_date: Optional[datetime] = None
    probability: Optional[int] = Field(None, ge=0, le=100)
    description: Optional[str] = None
    owner: Optional[str] = Field(None, max_length=100)


class OpportunityCreate(OpportunityBase):
    account_id: str


class OpportunityUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    stage_id: Optional[int] = None
    amount: Optional[float] = None
    close_date: Optional[datetime] = None
    probability: Optional[int] = Field(None, ge=0, le=100)
    description: Optional[str] = None
    owner: Optional[str] = Field(None, max_length=100)


class OpportunityResponse(OpportunityBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    account_id: str
    created_at: datetime
    updated_at: datetime


# Activity Schemas
class ActivityBase(BaseModel):
    type: str = Field(..., pattern="^(call|email|meeting|note)$")
    subject: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    activity_date: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=0)
    owner: Optional[str] = Field(None, max_length=100)


class ActivityCreate(ActivityBase):
    opportunity_id: Optional[str] = None
    contact_id: Optional[str] = None


class ActivityResponse(ActivityBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    opportunity_id: Optional[str]
    contact_id: Optional[str]
    created_at: datetime


# Pagination Response
class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    size: int
    pages: int
