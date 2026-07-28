"""SQLAlchemy models for Workday HCM simulation."""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Department(Base):
    __tablename__ = "departments"
    __table_args__ = {"schema": "workday"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    manager_name: Mapped[Optional[str]] = mapped_column(String(200))
    location: Mapped[Optional[str]] = mapped_column(String(100))
    headcount: Mapped[int] = mapped_column(Integer, default=0)
    budget: Mapped[Optional[float]] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    employees: Mapped[list["Employee"]] = relationship(back_populates="department")


class Position(Base):
    __tablename__ = "positions"
    __table_args__ = {"schema": "workday"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    department_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("workday.departments.id"))
    grade: Mapped[Optional[str]] = mapped_column(String(20))
    min_salary: Mapped[Optional[float]] = mapped_column(Float)
    max_salary: Mapped[Optional[float]] = mapped_column(Float)
    is_open: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = {"schema": "workday"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    department_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("workday.departments.id"))
    job_title: Mapped[Optional[str]] = mapped_column(String(200))
    hire_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    employment_status: Mapped[str] = mapped_column(String(50), default="active")
    salary: Mapped[Optional[float]] = mapped_column(Float)
    manager_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("workday.employees.id"))
    location: Mapped[Optional[str]] = mapped_column(String(100))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    department: Mapped[Optional["Department"]] = relationship(back_populates="employees")
    leave_requests: Mapped[list["LeaveRequest"]] = relationship(back_populates="employee")
    payroll_records: Mapped[list["PayrollRecord"]] = relationship(back_populates="employee")


class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    __table_args__ = {"schema": "workday"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_id: Mapped[str] = mapped_column(String(20), ForeignKey("workday.employees.id"), nullable=False)
    leave_type: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    days_requested: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    reason: Mapped[Optional[str]] = mapped_column(Text)
    approved_by: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    employee: Mapped["Employee"] = relationship(back_populates="leave_requests")


class PayrollRecord(Base):
    __tablename__ = "payroll_records"
    __table_args__ = {"schema": "workday"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_id: Mapped[str] = mapped_column(String(20), ForeignKey("workday.employees.id"), nullable=False)
    pay_period: Mapped[str] = mapped_column(String(20), nullable=False)
    gross_pay: Mapped[float] = mapped_column(Float, nullable=False)
    tax_deduction: Mapped[float] = mapped_column(Float, default=0.0)
    benefits_deduction: Mapped[float] = mapped_column(Float, default=0.0)
    net_pay: Mapped[float] = mapped_column(Float, nullable=False)
    payment_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    employee: Mapped["Employee"] = relationship(back_populates="payroll_records")
