"""SQLAlchemy models for Jira ticketing simulation."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = {"schema": "jira"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    key: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    lead: Mapped[Optional[str]] = mapped_column(String(200))
    project_type: Mapped[str] = mapped_column(String(50), default="software")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    issues: Mapped[list["Issue"]] = relationship(back_populates="project")
    sprints: Mapped[list["Sprint"]] = relationship(back_populates="project")


class Sprint(Base):
    __tablename__ = "sprints"
    __table_args__ = {"schema": "jira"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(20), ForeignKey("jira.projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    goal: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="planning")
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project: Mapped["Project"] = relationship(back_populates="sprints")
    issues: Mapped[list["Issue"]] = relationship(back_populates="sprint")


class Issue(Base):
    __tablename__ = "issues"
    __table_args__ = {"schema": "jira"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    issue_key: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    project_id: Mapped[str] = mapped_column(String(20), ForeignKey("jira.projects.id"), nullable=False)
    sprint_id: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("jira.sprints.id"))
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    issue_type: Mapped[str] = mapped_column(String(50), default="task")
    status: Mapped[str] = mapped_column(String(50), default="todo")
    priority: Mapped[str] = mapped_column(String(50), default="medium")
    assignee: Mapped[Optional[str]] = mapped_column(String(200))
    reporter: Mapped[Optional[str]] = mapped_column(String(200))
    story_points: Mapped[Optional[int]] = mapped_column(Integer)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project: Mapped["Project"] = relationship(back_populates="issues")
    sprint: Mapped[Optional["Sprint"]] = relationship(back_populates="issues")
    comments: Mapped[list["Comment"]] = relationship(back_populates="issue", cascade="all, delete-orphan")


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = {"schema": "jira"}

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    issue_id: Mapped[str] = mapped_column(String(20), ForeignKey("jira.issues.id"), nullable=False)
    author: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    issue: Mapped["Issue"] = relationship(back_populates="comments")
