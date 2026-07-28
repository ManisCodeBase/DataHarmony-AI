"""Execution trace lookup endpoint."""

from fastapi import APIRouter, HTTPException, Request
from schemas import NodeLogEntry, TraceResponse

router = APIRouter(tags=["Traces"])


@router.get("/traces/{trace_id}", response_model=TraceResponse)
async def get_trace(trace_id: str, request: Request) -> TraceResponse:
    """Return node execution log entries for a given trace ID."""
    trace_store = getattr(request.app.state, "trace_store", {})
    entries = trace_store.get(trace_id)

    if entries is None:
        raise HTTPException(status_code=404, detail="Trace not found")

    return TraceResponse(trace_id=trace_id, entries=entries)
