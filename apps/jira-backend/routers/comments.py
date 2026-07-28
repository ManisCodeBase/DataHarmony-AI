"""Comment CRUD router for Jira API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Comment, Issue
from schemas import CommentCreate, CommentUpdate, CommentResponse, PaginatedResponse

router = APIRouter(prefix="/comments", tags=["Comments"])


def generate_comment_id() -> str:
    return f"CMT-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_comments(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    issue_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    query = select(Comment)
    count_query = select(func.count(Comment.id))

    if issue_id:
        query = query.where(Comment.issue_id == issue_id)
        count_query = count_query.where(Comment.issue_id == issue_id)

    total = await db.scalar(count_query)

    query = query.offset((page - 1) * size).limit(size).order_by(Comment.created_at.desc())
    result = await db.execute(query)
    comments = result.scalars().all()

    return PaginatedResponse(
        items=[CommentResponse.model_validate(c) for c in comments],
        total=total or 0,
        page=page,
        size=size,
        pages=((total or 0) + size - 1) // size,
    )


@router.get("/{comment_id}", response_model=CommentResponse)
async def get_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=404, detail=f"Comment {comment_id} not found")
    return CommentResponse.model_validate(comment)


@router.post("", response_model=CommentResponse, status_code=201)
async def create_comment(
    comment_data: CommentCreate,
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    issue_result = await db.execute(select(Issue).where(Issue.id == comment_data.issue_id))
    if not issue_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Issue {comment_data.issue_id} not found")

    comment = Comment(id=generate_comment_id(), **comment_data.model_dump())
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return CommentResponse.model_validate(comment)


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: str,
    comment_data: CommentUpdate,
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=404, detail=f"Comment {comment_id} not found")

    for field, value in comment_data.model_dump(exclude_unset=True).items():
        setattr(comment, field, value)

    await db.commit()
    await db.refresh(comment)
    return CommentResponse.model_validate(comment)


@router.delete("/{comment_id}", status_code=204)
async def delete_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=404, detail=f"Comment {comment_id} not found")
    await db.delete(comment)
    await db.commit()
