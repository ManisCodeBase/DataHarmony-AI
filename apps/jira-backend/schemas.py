"""Pydantic schemas for Jira ticketing simulation API."""

from datetime import datetime
from typing import Optional, Generic, TypeVar
from pydantic import BaseModel, Field, ConfigDict

T = TypeVar("T")


# ─── Project Schemas ──────────────────────────────────────────────────────────

class ProjectBase(BaseModel):
    key: str = Field(..., min_length=1, max_length=10)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    lead: Optional[str] = Field(None, max_length=200)
    project_type: str = Field("software", max_length=50)
    is_active: bool = True


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    key: Optional[str] = Field(None, min_length=1, max_length=10)
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    lead: Optional[str] = Field(None, max_length=200)
    project_type: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None


class ProjectResponse(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── Sprint Schemas ───────────────────────────────────────────────────────────

class SprintBase(BaseModel):
    project_id: str
    name: str = Field(..., min_length=1, max_length=200)
    goal: Optional[str] = None
    status: str = Field("planning", max_length=50)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class SprintCreate(SprintBase):
    pass


class SprintUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    goal: Optional[str] = None
    status: Optional[str] = Field(None, max_length=50)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class SprintResponse(SprintBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime


# ─── Issue Schemas ────────────────────────────────────────────────────────────

class IssueBase(BaseModel):
    project_id: str
    sprint_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    issue_type: str = Field("task", max_length=50)
    status: str = Field("todo", max_length=50)
    priority: str = Field("medium", max_length=50)
    assignee: Optional[str] = Field(None, max_length=200)
    reporter: Optional[str] = Field(None, max_length=200)
    story_points: Optional[int] = Field(None, ge=0)
    due_date: Optional[datetime] = None


class IssueCreate(IssueBase):
    issue_key: Optional[str] = Field(None, max_length=30)


class IssueUpdate(BaseModel):
    sprint_id: Optional[str] = None
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    issue_type: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, max_length=50)
    priority: Optional[str] = Field(None, max_length=50)
    assignee: Optional[str] = Field(None, max_length=200)
    reporter: Optional[str] = Field(None, max_length=200)
    story_points: Optional[int] = Field(None, ge=0)
    due_date: Optional[datetime] = None
    resolved_at: Optional[datetime] = None


class IssueResponse(IssueBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_key: str
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


# ─── Comment Schemas ──────────────────────────────────────────────────────────

class CommentBase(BaseModel):
    issue_id: str
    author: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1)


class CommentCreate(CommentBase):
    pass


class CommentUpdate(BaseModel):
    author: Optional[str] = Field(None, min_length=1, max_length=200)
    body: Optional[str] = Field(None, min_length=1)


class CommentResponse(CommentBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


# ─── Pagination ───────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    size: int
    pages: int
