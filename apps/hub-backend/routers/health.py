"""Health check endpoint with MCP server status and checkpointer status."""

from fastapi import APIRouter, Request
from schemas import CheckpointerStatus, HealthResponse, MCPServerStatus
from settings import settings

router = APIRouter(tags=["Health"])


def _build_health_response(request: Request) -> HealthResponse:
    pool = request.app.state.mcp_pool
    pool_health = pool.get_health()
    mcp_servers: dict[str, MCPServerStatus] = {
        name: MCPServerStatus(
            connected=sh.connected,
            tools=sh.tools,
            error=sh.error,
        )
        for name, sh in pool_health.servers.items()
    }

    # Include checkpointer health when v6_memory or higher
    checkpointer_status: CheckpointerStatus | None = None
    if settings.hub_mode_at_least("v6_memory"):
        checkpointer = getattr(request.app.state, "checkpointer", None)
        if checkpointer is not None:
            checkpointer_status = CheckpointerStatus(connected=True)
        else:
            checkpointer_status = CheckpointerStatus(
                connected=False,
                error="AsyncPostgresSaver not initialised. Check LANGGRAPH_CHECKPOINT_URL.",
            )

    return HealthResponse(
        status=pool_health.status,
        mcp_servers=mcp_servers,
        total_tools_available=pool_health.total_tools_available,
        total_tools_expected=pool_health.total_tools_expected,
        checkpointer=checkpointer_status,
    )


@router.get("/health", response_model=HealthResponse)
async def get_health(request: Request) -> HealthResponse:
    """Return overall system health and per-MCP-server status (+ checkpointer in v6 modes)."""
    return _build_health_response(request)


@router.post("/health/refresh", response_model=HealthResponse)
async def refresh_health(request: Request) -> HealthResponse:
    """Re-probe all MCP servers and return updated health.

    Call this after starting MCP servers that were down when the hub launched.
    The hub does NOT need to be restarted — this re-initialises the client pool
    in place and rebuilds the tool registry.
    """
    pool = request.app.state.mcp_pool
    await pool.re_initialize()
    return _build_health_response(request)
