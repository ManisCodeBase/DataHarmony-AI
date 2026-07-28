"""Main FastAPI application for Salesforce CRM Simulation."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from database import engine, Base
from routers import (
    health_router,
    accounts_router,
    contacts_router,
    opportunities_router,
    activities_router,
    stages_router,
)

# Initialize OpenTelemetry if connection string is available
if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
        configure_azure_monitor(
            connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"],
            service_name="salesforce-api",
        )
    except ImportError:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Salesforce CRM Simulation API",
    description="Simulated Salesforce CRM API for MCP demonstration",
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
app.include_router(accounts_router, prefix="/api")
app.include_router(contacts_router, prefix="/api")
app.include_router(opportunities_router, prefix="/api")
app.include_router(activities_router, prefix="/api")
app.include_router(stages_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint returning API info."""
    return {
        "name": "Salesforce CRM Simulation API",
        "version": "1.0.0",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5001")),
        reload=os.getenv("APP_ENV") == "development",
    )
