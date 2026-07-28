"""Main FastAPI application for SAP ERP Simulation."""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from database import engine, Base
from routers import (
    health_router,
    materials_router,
    inventory_router,
    purchase_orders_router,
    vendors_router,
    cost_centers_router,
)

if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
        configure_azure_monitor(
            connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"],
            service_name="sap-api",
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
    title="SAP ERP Simulation API",
    description="Simulated SAP ERP API for MCP demonstration",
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
app.include_router(materials_router, prefix="/api")
app.include_router(inventory_router, prefix="/api")
app.include_router(purchase_orders_router, prefix="/api")
app.include_router(vendors_router, prefix="/api")
app.include_router(cost_centers_router, prefix="/api")


@app.get("/")
async def root():
    return {"name": "SAP ERP Simulation API", "version": "1.0.0", "status": "running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5002")),
        reload=os.getenv("APP_ENV") == "development",
    )
