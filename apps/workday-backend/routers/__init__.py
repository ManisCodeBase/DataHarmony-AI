from .health import router as health_router
from .employees import router as employees_router
from .departments import router as departments_router
from .positions import router as positions_router
from .leave_requests import router as leave_requests_router
from .payroll import router as payroll_router

__all__ = [
    "health_router",
    "employees_router",
    "departments_router",
    "positions_router",
    "leave_requests_router",
    "payroll_router",
]
