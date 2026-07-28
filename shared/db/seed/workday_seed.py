"""Workday HCM seed data script."""
import asyncio
import os
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/mcp_demo")

DEPARTMENTS = [
    {"id": "DEPT-001", "code": "DEPT-ENG", "name": "Engineering", "manager_name": "Sarah Chen", "location": "San Francisco", "headcount": 45, "budget": 8000000.0},
    {"id": "DEPT-002", "code": "DEPT-SAL", "name": "Sales", "manager_name": "Michael Brown", "location": "New York", "headcount": 30, "budget": 5000000.0},
    {"id": "DEPT-003", "code": "DEPT-MKT", "name": "Marketing", "manager_name": "Emma Wilson", "location": "Austin", "headcount": 20, "budget": 3000000.0},
    {"id": "DEPT-004", "code": "DEPT-HR", "name": "Human Resources", "manager_name": "David Garcia", "location": "Chicago", "headcount": 12, "budget": 1500000.0},
    {"id": "DEPT-005", "code": "DEPT-FIN", "name": "Finance", "manager_name": "Jennifer Lee", "location": "Boston", "headcount": 18, "budget": 2500000.0},
]

EMPLOYEES = [
    {"id": "EMP-001", "employee_number": "WD-10001", "first_name": "James", "last_name": "Anderson", "email": "j.anderson@company.com", "department_id": "DEPT-001", "job_title": "Senior Software Engineer", "employment_status": "active", "salary": 145000.0, "location": "San Francisco"},
    {"id": "EMP-002", "employee_number": "WD-10002", "first_name": "Maria", "last_name": "Rodriguez", "email": "m.rodriguez@company.com", "department_id": "DEPT-002", "job_title": "Account Executive", "employment_status": "active", "salary": 95000.0, "location": "New York"},
    {"id": "EMP-003", "employee_number": "WD-10003", "first_name": "Robert", "last_name": "Thompson", "email": "r.thompson@company.com", "department_id": "DEPT-001", "job_title": "DevOps Engineer", "employment_status": "active", "salary": 130000.0, "location": "San Francisco"},
    {"id": "EMP-004", "employee_number": "WD-10004", "first_name": "Jennifer", "last_name": "Martinez", "email": "j.martinez@company.com", "department_id": "DEPT-003", "job_title": "Marketing Manager", "employment_status": "active", "salary": 110000.0, "location": "Austin"},
    {"id": "EMP-005", "employee_number": "WD-10005", "first_name": "William", "last_name": "Johnson", "email": "w.johnson@company.com", "department_id": "DEPT-005", "job_title": "Financial Analyst", "employment_status": "active", "salary": 88000.0, "location": "Boston"},
    {"id": "EMP-006", "employee_number": "WD-10006", "first_name": "Patricia", "last_name": "Williams", "email": "p.williams@company.com", "department_id": "DEPT-004", "job_title": "HR Business Partner", "employment_status": "active", "salary": 92000.0, "location": "Chicago"},
    {"id": "EMP-007", "employee_number": "WD-10007", "first_name": "Christopher", "last_name": "Brown", "email": "c.brown@company.com", "department_id": "DEPT-001", "job_title": "Frontend Developer", "employment_status": "active", "salary": 120000.0, "location": "San Francisco"},
    {"id": "EMP-008", "employee_number": "WD-10008", "first_name": "Linda", "last_name": "Davis", "email": "l.davis@company.com", "department_id": "DEPT-002", "job_title": "Sales Director", "employment_status": "active", "salary": 165000.0, "location": "New York"},
    {"id": "EMP-009", "employee_number": "WD-10009", "first_name": "Matthew", "last_name": "Wilson", "email": "m.wilson@company.com", "department_id": "DEPT-003", "job_title": "Content Strategist", "employment_status": "active", "salary": 85000.0, "location": "Austin"},
    {"id": "EMP-010", "employee_number": "WD-10010", "first_name": "Barbara", "last_name": "Taylor", "email": "b.taylor@company.com", "department_id": "DEPT-005", "job_title": "Controller", "employment_status": "active", "salary": 135000.0, "location": "Boston"},
    {"id": "EMP-011", "employee_number": "WD-10011", "first_name": "Daniel", "last_name": "Moore", "email": "d.moore@company.com", "department_id": "DEPT-001", "job_title": "Backend Engineer", "employment_status": "active", "salary": 140000.0, "location": "San Francisco"},
    {"id": "EMP-012", "employee_number": "WD-10012", "first_name": "Elizabeth", "last_name": "Jackson", "email": "e.jackson@company.com", "department_id": "DEPT-002", "job_title": "Sales Engineer", "employment_status": "active", "salary": 115000.0, "location": "Chicago"},
    {"id": "EMP-013", "employee_number": "WD-10013", "first_name": "Joseph", "last_name": "Harris", "email": "j.harris@company.com", "department_id": "DEPT-004", "job_title": "Recruiter", "employment_status": "on_leave", "salary": 75000.0, "location": "Chicago"},
    {"id": "EMP-014", "employee_number": "WD-10014", "first_name": "Susan", "last_name": "Clark", "email": "s.clark@company.com", "department_id": "DEPT-003", "job_title": "Brand Manager", "employment_status": "active", "salary": 105000.0, "location": "Austin"},
    {"id": "EMP-015", "employee_number": "WD-10015", "first_name": "Thomas", "last_name": "Lewis", "email": "t.lewis@company.com", "department_id": "DEPT-001", "job_title": "Data Engineer", "employment_status": "active", "salary": 135000.0, "location": "San Francisco"},
    {"id": "EMP-016", "employee_number": "WD-10016", "first_name": "Jessica", "last_name": "Robinson", "email": "j.robinson@company.com", "department_id": "DEPT-005", "job_title": "Accountant", "employment_status": "active", "salary": 78000.0, "location": "Boston"},
    {"id": "EMP-017", "employee_number": "WD-10017", "first_name": "Charles", "last_name": "Walker", "email": "c.walker@company.com", "department_id": "DEPT-001", "job_title": "QA Engineer", "employment_status": "active", "salary": 100000.0, "location": "Remote"},
    {"id": "EMP-018", "employee_number": "WD-10018", "first_name": "Sarah", "last_name": "Hall", "email": "s.hall@company.com", "department_id": "DEPT-002", "job_title": "Business Development Manager", "employment_status": "active", "salary": 120000.0, "location": "New York"},
    {"id": "EMP-019", "employee_number": "WD-10019", "first_name": "Anthony", "last_name": "Young", "email": "a.young@company.com", "department_id": "DEPT-003", "job_title": "SEO Specialist", "employment_status": "active", "salary": 72000.0, "location": "Austin"},
    {"id": "EMP-020", "employee_number": "WD-10020", "first_name": "Karen", "last_name": "Allen", "email": "k.allen@company.com", "department_id": "DEPT-004", "job_title": "HR Manager", "employment_status": "active", "salary": 98000.0, "location": "Chicago"},
]

LEAVE_REQUESTS = [
    {"id": "LR-001", "employee_id": "EMP-001", "leave_type": "annual", "days_requested": 5, "status": "approved", "reason": "Family vacation", "approved_by": "Sarah Chen"},
    {"id": "LR-002", "employee_id": "EMP-003", "leave_type": "sick", "days_requested": 2, "status": "approved", "reason": "Medical appointment", "approved_by": "Sarah Chen"},
    {"id": "LR-003", "employee_id": "EMP-013", "leave_type": "maternity", "days_requested": 84, "status": "approved", "reason": "Maternity leave", "approved_by": "David Garcia"},
    {"id": "LR-004", "employee_id": "EMP-005", "leave_type": "personal", "days_requested": 1, "status": "pending", "reason": "Personal errands", "approved_by": None},
    {"id": "LR-005", "employee_id": "EMP-007", "leave_type": "annual", "days_requested": 10, "status": "approved", "reason": "International travel", "approved_by": "Sarah Chen"},
    {"id": "LR-006", "employee_id": "EMP-009", "leave_type": "sick", "days_requested": 3, "status": "approved", "reason": "Flu recovery", "approved_by": "Emma Wilson"},
    {"id": "LR-007", "employee_id": "EMP-012", "leave_type": "annual", "days_requested": 7, "status": "pending", "reason": "Summer vacation", "approved_by": None},
    {"id": "LR-008", "employee_id": "EMP-015", "leave_type": "personal", "days_requested": 2, "status": "rejected", "reason": "Personal matter", "approved_by": "Sarah Chen"},
    {"id": "LR-009", "employee_id": "EMP-018", "leave_type": "annual", "days_requested": 5, "status": "approved", "reason": "Holiday break", "approved_by": "Michael Brown"},
    {"id": "LR-010", "employee_id": "EMP-020", "leave_type": "sick", "days_requested": 1, "status": "approved", "reason": "Not feeling well", "approved_by": "David Garcia"},
    {"id": "LR-011", "employee_id": "EMP-002", "leave_type": "annual", "days_requested": 3, "status": "pending", "reason": "Conference attendance", "approved_by": None},
    {"id": "LR-012", "employee_id": "EMP-004", "leave_type": "annual", "days_requested": 5, "status": "approved", "reason": "Vacation", "approved_by": "Emma Wilson"},
    {"id": "LR-013", "employee_id": "EMP-006", "leave_type": "personal", "days_requested": 1, "status": "approved", "reason": "Doctor visit", "approved_by": "David Garcia"},
    {"id": "LR-014", "employee_id": "EMP-010", "leave_type": "annual", "days_requested": 8, "status": "approved", "reason": "Sabbatical", "approved_by": "Jennifer Lee"},
    {"id": "LR-015", "employee_id": "EMP-016", "leave_type": "sick", "days_requested": 2, "status": "approved", "reason": "Health issue", "approved_by": "Jennifer Lee"},
]


async def seed_database():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        await session.execute(text("CREATE SCHEMA IF NOT EXISTS workday"))
        await session.commit()

        # Seed departments
        for d in DEPARTMENTS:
            await session.execute(text("""
                INSERT INTO workday.departments (id, code, name, manager_name, location, headcount, budget, created_at, updated_at)
                VALUES (:id, :code, :name, :manager_name, :location, :headcount, :budget, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), d)

        await session.commit()

        # Seed employees
        for e in EMPLOYEES:
            hire_date = datetime.utcnow() - timedelta(days=random.randint(365, 2000))
            await session.execute(text("""
                INSERT INTO workday.employees (id, employee_number, first_name, last_name, email, department_id, job_title, hire_date, employment_status, salary, location, created_at, updated_at)
                VALUES (:id, :employee_number, :first_name, :last_name, :email, :department_id, :job_title, :hire_date, :employment_status, :salary, :location, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), {**e, "hire_date": hire_date})

        await session.commit()

        # Seed leave requests
        for lr in LEAVE_REQUESTS:
            start = datetime.utcnow() - timedelta(days=random.randint(1, 60))
            end = start + timedelta(days=lr["days_requested"])
            await session.execute(text("""
                INSERT INTO workday.leave_requests (id, employee_id, leave_type, start_date, end_date, days_requested, status, reason, approved_by, created_at, updated_at)
                VALUES (:id, :employee_id, :leave_type, :start_date, :end_date, :days_requested, :status, :reason, :approved_by, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), {**lr, "start_date": start, "end_date": end})

        await session.commit()

        # Seed 20 payroll records
        pay_periods = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
        for i, emp in enumerate(EMPLOYEES[:20]):
            pay_period = pay_periods[i % len(pay_periods)]
            gross = emp["salary"] / 12
            tax = gross * 0.22
            benefits = gross * 0.05
            net = gross - tax - benefits
            pay_id = f"PAY-{str(i + 1).zfill(3)}"
            pay_date = datetime.utcnow() - timedelta(days=(5 - i % len(pay_periods)) * 30)
            await session.execute(text("""
                INSERT INTO workday.payroll_records (id, employee_id, pay_period, gross_pay, tax_deduction, benefits_deduction, net_pay, payment_date, status, created_at)
                VALUES (:id, :employee_id, :pay_period, :gross, :tax, :benefits, :net, :pay_date, 'paid', NOW())
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": pay_id,
                "employee_id": emp["id"],
                "pay_period": pay_period,
                "gross": round(gross, 2),
                "tax": round(tax, 2),
                "benefits": round(benefits, 2),
                "net": round(net, 2),
                "pay_date": pay_date,
            })

        await session.commit()

    await engine.dispose()
    print("Workday seed data inserted successfully")


if __name__ == "__main__":
    asyncio.run(seed_database())
