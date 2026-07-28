"""Routers package for Salesforce API."""

from .health import router as health_router
from .accounts import router as accounts_router
from .contacts import router as contacts_router
from .opportunities import router as opportunities_router
from .activities import router as activities_router
from .stages import router as stages_router

__all__ = [
    "health_router",
    "accounts_router",
    "contacts_router",
    "opportunities_router",
    "activities_router",
    "stages_router",
]
