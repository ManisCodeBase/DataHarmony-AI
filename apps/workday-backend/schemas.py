"""Pydantic schemas for Workday HCM simulation API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# ─── Department Schemas ───────────────────────────────────────────────────────

class DepartmentBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=200)
    manager_name: Optional[str] = Field(None, max_length=200)
    location: Optional[str] = Field(None, max_length=100)
    headcount: int = Field(0, ge=0)
    budget: Optional[float] = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=20)
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    manager_name: Optional[str] = Field(None, max_length=200)
    location: Optional[str] = Field(None, max_length=100)
    headcount: Optional[int] = Field(None, ge=0)
    budget: Optional[float] = None


class DepartmentResponse(DepartmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── Position Schemas ─────────────────────────────────────────────────────────

class PositionBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    department_id: Optional[str] = None
    grade: Optional[str] = Field(None, max_length=20)
    min_salary: Optional[float] = None
    max_salary: Optional[float] = None
    is_open: bool = False


class PositionCreate(PositionBase):
    pass


class PositionUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    department_id: Optional[str] = None
    grade: Optional[str] = Field(None, max_length=20)
    min_salary: Optional[float] = None
    max_salary: Optional[float] = None
    is_open: Optional[bool] = None


class PositionResponse(PositionBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime


# ─── Employee Schemas ─────────────────────────────────────────────────────────

class EmployeeBase(BaseModel):
    employee_number: str = Field(..., min_length=1, max_length=20)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., max_length=255)
    department_id: Optional[str] = None
    job_title: Optional[str] = Field(None, max_length=200)
    hire_date: Optional[datetime] = None
    employment_status: str = Field("active", max_length=50)
    salary: Optional[float] = None
    manager_id: Optional[str] = None
    location: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=255)
    department_id: Optional[str] = None
    job_title: Optional[str] = Field(None, max_length=200)
    hire_date: Optional[datetime] = None
    employment_status: Optional[str] = Field(None, max_length=50)
    salary: Optional[float] = None
    manager_id: Optional[str] = None
    location: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)


class EmployeeResponse(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── LeaveRequest Schemas ─────────────────────────────────────────────────────

class LeaveRequestBase(BaseModel):
    employee_id: str
    leave_type: str = Field(..., max_length=50)
    start_date: datetime
    end_date: datetime
    days_requested: int = Field(..., ge=1)
    status: str = Field("pending", max_length=50)
    reason: Optional[str] = None
    approved_by: Optional[str] = Field(None, max_length=200)


class LeaveRequestCreate(LeaveRequestBase):
    pass


class LeaveRequestUpdate(BaseModel):
    leave_type: Optional[str] = Field(None, max_length=50)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    days_requested: Optional[int] = Field(None, ge=1)
    status: Optional[str] = Field(None, max_length=50)
    reason: Optional[str] = None
    approved_by: Optional[str] = Field(None, max_length=200)


class LeaveRequestResponse(LeaveRequestBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── PayrollRecord Schemas ────────────────────────────────────────────────────

class PayrollRecordBase(BaseModel):
    employee_id: str
    pay_period: str = Field(..., max_length=20)
    gross_pay: float
    tax_deduction: float = 0.0
    benefits_deduction: float = 0.0
    net_pay: float
    payment_date: Optional[datetime] = None
    status: str = Field("pending", max_length=50)


class PayrollRecordCreate(PayrollRecordBase):
    pass


class PayrollRecordUpdate(BaseModel):
    pay_period: Optional[str] = Field(None, max_length=20)
    gross_pay: Optional[float] = None
    tax_deduction: Optional[float] = None
    benefits_deduction: Optional[float] = None
    net_pay: Optional[float] = None
    payment_date: Optional[datetime] = None
    status: Optional[str] = Field(None, max_length=50)


class PayrollRecordResponse(PayrollRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime


# ─── Pagination ───────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    size: int
    pages: int
