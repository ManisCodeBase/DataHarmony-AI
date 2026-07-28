"""Server-Sent Events (SSE) endpoint for real-time graph events."""

import asyncio
import json
import logging
from collections import deque
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Events"])

# Global event queue (in-memory, per-process)
_event_queues: list[asyncio.Queue] = []
_event_log: deque = deque(maxlen=50)


def get_event_log() -> list[dict[str, Any]]:
    return list(_event_log)


async def broadcast_event(event: dict[str, Any]) -> None:
    """Publish an event to all connected SSE clients and the FIFO log."""
    _event_log.append(event)
    dead_queues = []
    for q in _event_queues:
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            dead_queues.append(q)
    for q in dead_queues:
        try:
            _event_queues.remove(q)
        except ValueError:
            pass


@router.get("/graph/events")
async def graph_events(request: Request) -> StreamingResponse:
    """Subscribe to real-time graph execution events via SSE."""
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    _event_queues.append(queue)

    async def event_stream():
        try:
            # Send buffered events first
            for event in list(_event_log):
                yield f"data: {json.dumps(event)}\n\n"

            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            try:
                _event_queues.remove(queue)
            except ValueError:
                pass

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
