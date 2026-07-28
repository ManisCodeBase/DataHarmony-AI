"""Main FastAPI application for Workday HCM Simulation."""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from database import engine, Base
from routers import (
    health_router,
    employees_router,
    departments_router,
    positions_router,
    leave_requests_router,
    payroll_router,
)

if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
        configure_azure_monitor(
            connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"],
            service_name="workday-api",
        )
    except ImportError:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Workday HCM Simulation API",
    description="Simulated Workday HCM API for MCP demonstration",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(employees_router, prefix="/api")
app.include_router(departments_router, prefix="/api")
app.include_router(positions_router, prefix="/api")
app.include_router(leave_requests_router, prefix="/api")
app.include_router(payroll_router, prefix="/api")


@app.get("/")
async def root():
    return {"name": "Workday HCM Simulation API", "version": "1.0.0", "status": "running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5003")),
        reload=os.getenv("APP_ENV") == "development",
    )
