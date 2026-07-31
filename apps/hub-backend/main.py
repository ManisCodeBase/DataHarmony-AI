"""Hub Backend — FastAPI application entry point."""

import sys

# psycopg3 (AsyncConnectionPool) requires SelectorEventLoop on Windows.
# Set the policy before any asyncio or uvicorn event loop is created.
if sys.platform == "win32":
    import asyncio as _asyncio
    _asyncio.set_event_loop_policy(_asyncio.WindowsSelectorEventLoopPolicy())

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from sqlalchemy import text

load_dotenv()

from settings import settings
from database import engine, Base
from telemetry import setup_telemetry

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _build_llm():
    """Build the primary LLM client (GPT-4o) for complex tasks.

    Used for: plan generation, report narrative, synthesis, tool selection.
    max_tokens=2048 is sufficient for all structured outputs and narratives.

    LLM_PROVIDER=openai  → direct OpenAI API (default for local dev)
    LLM_PROVIDER=azure   → Azure OpenAI (enterprise deployment)
    """
    if settings.use_azure:
        from langchain_openai import AzureChatOpenAI

        logger.info("LLM provider: Azure OpenAI (deployment=%s)", settings.azure_openai_deployment)
        return AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            azure_deployment=settings.azure_openai_deployment,
            api_version=settings.azure_openai_api_version,
            temperature=0,
            max_tokens=2048,
        )
    else:
        from langchain_openai import ChatOpenAI

        logger.info("LLM provider: OpenAI (model=%s)", settings.openai_model)
        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            temperature=0,
            max_tokens=2048,
        )


def _build_llm_mini():
    """Build a lightweight LLM client (GPT-4o-mini) for routing and validation.

    Used for: intent classification, analysis validation, observer decisions,
    conversation summarisation. max_tokens=600 covers all these use-cases
    with a comfortable margin while keeping costs minimal (~12× cheaper than GPT-4o).

    Falls back to the same provider as the primary LLM.
    """
    if settings.use_azure:
        from langchain_openai import AzureChatOpenAI

        logger.info("LLM mini provider: Azure OpenAI (deployment=%s)", settings.azure_openai_deployment)
        return AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            azure_deployment=settings.azure_openai_deployment,  # reuse same deployment for Azure
            api_version=settings.azure_openai_api_version,
            temperature=0,
            max_tokens=600,
        )
    else:
        from langchain_openai import ChatOpenAI

        logger.info("LLM mini provider: OpenAI (model=%s)", settings.openai_mini_model)
        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_mini_model,
            temperature=0,
            max_tokens=600,
        )


def _build_mcp_pool():
    from mcp_clients.pool import MCPClientPool
    return MCPClientPool()


async def _run_approval_sweeper(fastapi_app: FastAPI) -> None:
    """Background task: auto-reject approvals that have exceeded APPROVAL_TIMEOUT_MIN.

    Queries hub.pending_approvals by expires_at (indexed column) every 60 seconds.
    This avoids expensive checkpoint JSONB scanning — see data-model.md §1.3.
    """
    from datetime import datetime, timezone
    from sqlalchemy import text as sql_text
    from database import AsyncSessionLocal
    from graph.constants import APPROVAL_TIMEOUT_MIN

    logger.info("Approval sweeper started (interval=60s, timeout=%dmin)", APPROVAL_TIMEOUT_MIN)
    while True:
        await asyncio.sleep(60)
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    sql_text(
                        "SELECT thread_id, checkpoint_id, tool_name "
                        "FROM hub.pending_approvals "
                        "WHERE expires_at < NOW()"
                    )
                )
                stale_rows = result.fetchall()

            if not stale_rows:
                continue

            graph = getattr(fastapi_app.state, "graph", None)
            if graph is None:
                continue

            from langgraph.types import Command

            for row in stale_rows:
                thread_id = str(row.thread_id)
                tool_name = row.tool_name
                try:
                    config = {"configurable": {"thread_id": thread_id}}
                    await graph.ainvoke(
                        Command(resume={"decision": "timeout", "reason": "Approval timeout after 15 minutes"}),
                        config=config,
                    )
                    # Delete stale row
                    async with AsyncSessionLocal() as db:
                        await db.execute(
                            sql_text(
                                "DELETE FROM hub.pending_approvals "
                                "WHERE thread_id = :tid AND checkpoint_id = :cid"
                            ),
                            {"tid": thread_id, "cid": row.checkpoint_id},
                        )
                        await db.commit()
                    logger.info(
                        "Auto-rejected stale approval for thread=%s tool=%s",
                        thread_id, tool_name,
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Sweeper failed for thread=%s: %s", thread_id, exc)
        except Exception as exc:  # noqa: BLE001
            logger.error("Approval sweeper error: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    # Validate HUB_MODE before anything else
    settings.validate_hub_mode()
    logger.info("HUB_MODE=%s", settings.hub_mode)

    # Setup telemetry
    setup_telemetry()

    # Create database tables (app-owned models via SQLAlchemy)
    async with engine.begin() as conn:
        for schema in ("hub", "salesforce", "sap", "workday", "jira"):
            await conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created/verified")

    # Wire AsyncPostgresSaver when v6_memory or higher
    app.state.checkpointer = None
    _pg_pool = None
    if settings.checkpointer_enabled:
        try:
            import psycopg
            from psycopg_pool import AsyncConnectionPool
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

            # Step 1: Run setup() on an AUTOCOMMIT connection so that
            # "CREATE INDEX CONCURRENTLY" (used by AsyncPostgresSaver.setup())
            # is not wrapped in a transaction block (psycopg requirement).
            async with await psycopg.AsyncConnection.connect(
                settings.langgraph_checkpoint_url, autocommit=True
            ) as setup_conn:
                await AsyncPostgresSaver(setup_conn).setup()
            logger.info("AsyncPostgresSaver.setup() completed (checkpoint tables ready)")

            # Step 2: Create the pool for all runtime checkpointing operations.
            _pg_pool = AsyncConnectionPool(
                conninfo=settings.langgraph_checkpoint_url,
                max_size=20,
                open=False,
            )
            await _pg_pool.open()
            checkpointer = AsyncPostgresSaver(_pg_pool)
            app.state.checkpointer = checkpointer
            logger.info("AsyncPostgresSaver ready (pool connected)")
        except Exception as exc:
            logger.error("Failed to wire AsyncPostgresSaver: %s", exc)
            # Degrade gracefully — graph will run without persistence

    # Initialize MCP client pool
    app.state.mcp_pool = _build_mcp_pool()
    await app.state.mcp_pool.initialize()
    logger.info("MCP client pool initialized")

    # Build LLM
    llm = _build_llm()
    llm_mini = _build_llm_mini()

    # Build PDF generator
    from report.pdf_generator import PDFGenerator
    pdf_generator = PDFGenerator(output_dir=Path(settings.reports_dir))

    # Compile LangGraph (HUB_MODE-aware)
    from graph.graph_builder import build_graph
    app.state.graph = build_graph(
        pool=app.state.mcp_pool,
        llm=llm,
        llm_mini=llm_mini,
        pdf_generator=pdf_generator,
        checkpointer=app.state.checkpointer,
    )
    logger.info("LangGraph workflow compiled (HUB_MODE=%s)", settings.hub_mode)

    # In-memory trace store (trace_id → node_log)
    app.state.trace_store = {}

    # Start approval timeout sweeper (only when HITL is active)
    sweeper_task: asyncio.Task[Any] | None = None
    if settings.hub_mode_at_least("v6_hitl"):
        sweeper_task = asyncio.create_task(_run_approval_sweeper(app))
        logger.info("Approval sweeper background task started")

    yield

    # Shutdown
    if sweeper_task is not None:
        sweeper_task.cancel()
    await app.state.mcp_pool.shutdown()
    if _pg_pool is not None:
        await _pg_pool.close()
    await engine.dispose()
    logger.info("Hub backend shut down")


app = FastAPI(
    title="Agentic AI Hub Backend",
    description="Multi-agent report generation hub with MCP orchestration",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# NOTE: FastAPIInstrumentor.instrument_app() is intentionally omitted.
# opentelemetry-instrumentation-fastapi 0.63b1 crashes on CORS OPTIONS
# preflight requests (AttributeError: '_IncludedRouter' has no 'path').
# Tracing still works via setup_telemetry() + explicit get_tracer() spans.

# Include routers
from routers.health import router as health_router
from routers.chat import router as chat_router
from routers.reports import router as reports_router
from routers.events import router as events_router
from routers.traces import router as traces_router
from routers.cleanup_router import router as cleanup_router
from routers.conversations import router as conversations_router

app.include_router(health_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(events_router, prefix="/api")
app.include_router(traces_router, prefix="/api")
app.include_router(cleanup_router, prefix="/api")
# Feature 006 — only active when HUB_MODE=v6_memory+
app.include_router(conversations_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "Agentic AI Hub Backend",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.app_env == "development",
    )
