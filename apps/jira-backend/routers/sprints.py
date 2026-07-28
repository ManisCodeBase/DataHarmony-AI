"""Sprint CRUD router for Jira API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Sprint, Project
from schemas import SprintCreate, SprintUpdate, SprintResponse, PaginatedResponse

router = APIRouter(prefix="/sprints", tags=["Sprints"])


def generate_sprint_id() -> str:
    return f"SPR-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_sprints(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    project_id: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Sprint)
    count_query = select(func.count(Sprint.id))

    if project_id:
        query = query.where(Sprint.project_id == project_id)
        count_query = count_query.where(Sprint.project_id == project_id)

    if status:
        query = query.where(Sprint.status == status)
        count_query = count_query.where(Sprint.status == status)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Sprint.created_at.desc())
    result = await db.execute(query)
    sprints = result.scalars().all()

    return PaginatedResponse(
        items=[SprintResponse.model_validate(s) for s in sprints],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{sprint_id}", response_model=SprintResponse)
async def get_sprint(
    sprint_id: str,
    db: AsyncSession = Depends(get_db),
) -> SprintResponse:
    result = await db.execute(select(Sprint).where(Sprint.id == sprint_id))
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(status_code=404, detail=f"Sprint {sprint_id} not found")
    return SprintResponse.model_validate(sprint)


@router.post("", response_model=SprintResponse, status_code=201)
async def create_sprint(
    sprint_data: SprintCreate,
    db: AsyncSession = Depends(get_db),
) -> SprintResponse:
    proj_result = await db.execute(select(Project).where(Project.id == sprint_data.project_id))
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Project {sprint_data.project_id} not found")

    sprint = Sprint(id=generate_sprint_id(), **sprint_data.model_dump())
    db.add(sprint)
    await db.commit()
    await db.refresh(sprint)
    return SprintResponse.model_validate(sprint)


@router.put("/{sprint_id}", response_model=SprintResponse)
async def update_sprint(
    sprint_id: str,
    sprint_data: SprintUpdate,
    db: AsyncSession = Depends(get_db),
) -> SprintResponse:
    result = await db.execute(select(Sprint).where(Sprint.id == sprint_id))
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(status_code=404, detail=f"Sprint {sprint_id} not found")

    for field, value in sprint_data.model_dump(exclude_unset=True).items():
        setattr(sprint, field, value)

    await db.commit()
    await db.refresh(sprint)
    return SprintResponse.model_validate(sprint)


@router.delete("/{sprint_id}", status_code=204)
async def delete_sprint(
    sprint_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Sprint).where(Sprint.id == sprint_id))
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(status_code=404, detail=f"Sprint {sprint_id} not found")
    await db.delete(sprint)
    await db.commit()
