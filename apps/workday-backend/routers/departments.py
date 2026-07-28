"""Department CRUD router for Workday HCM API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Department
from schemas import DepartmentCreate, DepartmentUpdate, DepartmentResponse, PaginatedResponse

router = APIRouter(prefix="/departments", tags=["Departments"])


def generate_department_id() -> str:
    return f"DEPT-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_departments(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Department)
    count_query = select(func.count(Department.id))

    if search:
        search_filter = Department.name.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Department.created_at.desc())
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[DepartmentResponse.model_validate(d) for d in items],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{department_id}", response_model=DepartmentResponse)
async def get_department(
    department_id: str,
    db: AsyncSession = Depends(get_db),
) -> DepartmentResponse:
    result = await db.execute(select(Department).where(Department.id == department_id))
    department = result.scalar_one_or_none()
    if not department:
        raise HTTPException(status_code=404, detail=f"Department {department_id} not found")
    return DepartmentResponse.model_validate(department)


@router.post("", response_model=DepartmentResponse, status_code=201)
async def create_department(
    data: DepartmentCreate,
    db: AsyncSession = Depends(get_db),
) -> DepartmentResponse:
    department = Department(id=generate_department_id(), **data.model_dump())
    db.add(department)
    await db.commit()
    await db.refresh(department)
    return DepartmentResponse.model_validate(department)


@router.put("/{department_id}", response_model=DepartmentResponse)
async def update_department(
    department_id: str,
    data: DepartmentUpdate,
    db: AsyncSession = Depends(get_db),
) -> DepartmentResponse:
    result = await db.execute(select(Department).where(Department.id == department_id))
    department = result.scalar_one_or_none()
    if not department:
        raise HTTPException(status_code=404, detail=f"Department {department_id} not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(department, field, value)

    await db.commit()
    await db.refresh(department)
    return DepartmentResponse.model_validate(department)


@router.delete("/{department_id}", status_code=204)
async def delete_department(
    department_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Department).where(Department.id == department_id))
    department = result.scalar_one_or_none()
    if not department:
        raise HTTPException(status_code=404, detail=f"Department {department_id} not found")
    await db.delete(department)
    await db.commit()
