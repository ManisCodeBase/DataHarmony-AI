"""Routers package for SAP ERP API."""

from .health import router as health_router
from .materials import router as materials_router
from .inventory import router as inventory_router
from .purchase_orders import router as purchase_orders_router
from .vendors import router as vendors_router
from .cost_centers import router as cost_centers_router

__all__ = [
    "health_router",
    "materials_router",
    "inventory_router",
    "purchase_orders_router",
    "vendors_router",
    "cost_centers_router",
]
