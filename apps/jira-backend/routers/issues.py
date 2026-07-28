"""Issue CRUD router for Jira API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Issue, Project, Sprint
from schemas import IssueCreate, IssueUpdate, IssueResponse, PaginatedResponse

router = APIRouter(prefix="/issues", tags=["Issues"])


def generate_issue_id() -> str:
    return f"ISS-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_issues(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    project_id: Optional[str] = None,
    sprint_id: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assignee: Optional[str] = None,
    issue_type: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Issue)
    count_query = select(func.count(Issue.id))

    if project_id:
        query = query.where(Issue.project_id == project_id)
        count_query = count_query.where(Issue.project_id == project_id)

    if sprint_id:
        query = query.where(Issue.sprint_id == sprint_id)
        count_query = count_query.where(Issue.sprint_id == sprint_id)

    if status:
        query = query.where(Issue.status == status)
        count_query = count_query.where(Issue.status == status)

    if priority:
        query = query.where(Issue.priority == priority)
        count_query = count_query.where(Issue.priority == priority)

    if assignee:
        query = query.where(Issue.assignee == assignee)
        count_query = count_query.where(Issue.assignee == assignee)

    if issue_type:
        query = query.where(Issue.issue_type == issue_type)
        count_query = count_query.where(Issue.issue_type == issue_type)

    if search:
        search_filter = Issue.title.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Issue.created_at.desc())
    result = await db.execute(query)
    issues = result.scalars().all()

    return PaginatedResponse(
        items=[IssueResponse.model_validate(i) for i in issues],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{issue_id}", response_model=IssueResponse)
async def get_issue(
    issue_id: str,
    db: AsyncSession = Depends(get_db),
) -> IssueResponse:
    result = await db.execute(select(Issue).where(Issue.id == issue_id))
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail=f"Issue {issue_id} not found")
    return IssueResponse.model_validate(issue)


@router.post("", response_model=IssueResponse, status_code=201)
async def create_issue(
    issue_data: IssueCreate,
    db: AsyncSession = Depends(get_db),
) -> IssueResponse:
    proj_result = await db.execute(select(Project).where(Project.id == issue_data.project_id))
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Project {issue_data.project_id} not found")

    if issue_data.sprint_id:
        sprint_result = await db.execute(select(Sprint).where(Sprint.id == issue_data.sprint_id))
        if not sprint_result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail=f"Sprint {issue_data.sprint_id} not found")

    data = issue_data.model_dump()
    issue_key = data.pop("issue_key", None) or f"ISS-{uuid.uuid4().hex[:6].upper()}"

    issue = Issue(
        id=generate_issue_id(),
        issue_key=issue_key,
        **data,
    )
    db.add(issue)
    await db.commit()
    await db.refresh(issue)
    return IssueResponse.model_validate(issue)


@router.put("/{issue_id}", response_model=IssueResponse)
async def update_issue(
    issue_id: str,
    issue_data: IssueUpdate,
    db: AsyncSession = Depends(get_db),
) -> IssueResponse:
    result = await db.execute(select(Issue).where(Issue.id == issue_id))
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail=f"Issue {issue_id} not found")

    if issue_data.sprint_id is not None:
        sprint_result = await db.execute(select(Sprint).where(Sprint.id == issue_data.sprint_id))
        if not sprint_result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail=f"Sprint {issue_data.sprint_id} not found")

    for field, value in issue_data.model_dump(exclude_unset=True).items():
        setattr(issue, field, value)

    await db.commit()
    await db.refresh(issue)
    return IssueResponse.model_validate(issue)


@router.delete("/{issue_id}", status_code=204)
async def delete_issue(
    issue_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Issue).where(Issue.id == issue_id))
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail=f"Issue {issue_id} not found")
    await db.delete(issue)
    await db.commit()
