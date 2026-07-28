"""Routers package for Jira API."""

from .health import router as health_router
from .projects import router as projects_router
from .issues import router as issues_router
from .sprints import router as sprints_router
from .comments import router as comments_router

__all__ = [
    "health_router",
    "projects_router",
    "issues_router",
    "sprints_router",
    "comments_router",
]
