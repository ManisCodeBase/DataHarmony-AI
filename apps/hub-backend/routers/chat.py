"""Chat endpoint with SSE streaming of graph execution events."""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import text as sql_text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas import ChatRequest, ResumeRequest, ResumeResponse
from graph.state import create_initial_state
from report.archive import ReportArchiver
from routers.events import broadcast_event
from telemetry import get_tracer, get_current_trace_id
from settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Chat"])
archiver = ReportArchiver()


def _new_thread_id() -> str:
    return str(uuid.uuid4())


async def _upsert_conversation(
    db: AsyncSession,
    thread_id: str,
    message: str,
) -> None:
    """Create or update the conversations row for this thread."""
    title = message[:255] if message else ""
    await db.execute(
        sql_text(
            """
            INSERT INTO hub.conversations (thread_id, title, turn_count, last_activity, created_at)
            VALUES (:tid, :title, 1, NOW(), NOW())
            ON CONFLICT (thread_id) DO UPDATE
              SET turn_count    = hub.conversations.turn_count + 1,
                  last_activity = NOW()
            """
        ),
        {"tid": thread_id, "title": title},
    )
    await db.commit()


@router.post("/chat")
async def chat(
    request_body: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Process a chat message through the agentic workflow, stream SSE events.

    When HUB_MODE >= v6_memory, thread_id is persisted and passed as
    configurable into the graph so checkpointing resumes conversation context.
    """
    graph = request.app.state.graph
    trace_store = getattr(request.app.state, "trace_store", {})

    # Resolve thread_id: use provided or generate new
    thread_id = request_body.thread_id or _new_thread_id()

    tracer = get_tracer()

    async def event_stream():
        trace_id = str(uuid.uuid4()).replace("-", "")

        with tracer.start_as_current_span("hub.chat.request") as span:
            span.set_attribute("message_length", len(request_body.message))
            span.set_attribute("thread_id", thread_id)
            trace_id = get_current_trace_id() or trace_id
            span.set_attribute("trace_id", trace_id)

            # Notify start
            start_event = {
                "type": "node_start",
                "node": "ingest",
                "thread_id": thread_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            yield f"data: {json.dumps(start_event)}\n\n"
            await broadcast_event(start_event)

            initial_state = create_initial_state(
                request_body.message, trace_id, thread_id=thread_id
            )

            # Build graph config: include thread_id when checkpointer is active
            graph_config: dict[str, Any] = {}
            if settings.checkpointer_enabled:
                graph_config["configurable"] = {"thread_id": thread_id}

            # Track conversation in hub.conversations (when memory is enabled)
            if settings.hub_mode_at_least("v6_memory"):
                try:
                    await _upsert_conversation(db, thread_id, request_body.message)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Failed to upsert conversation: %s", exc)

            try:
                # Stream graph execution events
                final_state = None
                async for chunk in graph.astream(
                    initial_state,
                    config=graph_config if graph_config else None,
                    stream_mode="updates",
                ):
                    for node_name, node_update in chunk.items():
                        # ── Interrupt detection (v6_hitl+) ─────────────────────
                        # LangGraph 0.6 yields {"__interrupt__": [Interrupt(...)]} chunks
                        # when a node calls interrupt().  We detect this and emit the
                        # approval_required SSE event before the stream ends.
                        if node_name == "__interrupt__":
                            interrupts = node_update if isinstance(node_update, (list, tuple)) else [node_update]
                            for intr in interrupts:
                                payload = getattr(intr, "value", intr) if not isinstance(intr, dict) else intr
                                # Enrich with thread_id + latest checkpoint_id
                                payload["thread_id"] = thread_id
                                # Fetch latest checkpoint_id for concurrency guard
                                checkpointer = getattr(request.app.state, "checkpointer", None)
                                if checkpointer and graph_config:
                                    try:
                                        ckpt = await checkpointer.aget(graph_config)
                                        payload["checkpoint_id"] = ckpt.get("id", "") if ckpt else ""
                                    except Exception:  # noqa: BLE001
                                        payload["checkpoint_id"] = ""

                                # Insert into hub.pending_approvals (sweeper source)
                                if settings.hub_mode_at_least("v6_hitl"):
                                    try:
                                        await db.execute(
                                            sql_text(
                                                "INSERT INTO hub.pending_approvals "
                                                "(thread_id, checkpoint_id, tool_name, system, operation, expires_at) "
                                                "VALUES (:tid, :cid, :tool, :sys, :op, :exp::timestamptz) "
                                                "ON CONFLICT DO NOTHING"
                                            ),
                                            {
                                                "tid": thread_id,
                                                "cid": payload.get("checkpoint_id", ""),
                                                "tool": payload.get("tool_name", ""),
                                                "sys": payload.get("system", ""),
                                                "op": payload.get("operation", ""),
                                                "exp": payload.get("expires_at", ""),
                                            },
                                        )
                                        await db.commit()
                                    except Exception:  # noqa: BLE001
                                        logger.warning("Failed to insert pending_approvals row")

                                approval_event = {
                                    "type": "approval_required",
                                    "timestamp": datetime.now(timezone.utc).isoformat(),
                                    **{k: v for k, v in payload.items() if v is not None},
                                }
                                yield f"data: {json.dumps(approval_event)}\n\n"
                                await broadcast_event(approval_event)
                            continue

                        # ── Normal node update ───────────────────────────────
                        # Emit pending SSE events first:
                        # - plan_created / plan_step_* / plan_complete  (Wave 3)
                        # - handoff_start / handoff_end                 (Wave 5)
                        # - synthesis_findings                          (Wave 4)
                        for sse_evt in node_update.get("pending_sse_events", []):
                            yield f"data: {json.dumps(sse_evt)}\n\n"
                            await broadcast_event(sse_evt)

                        node_event = {
                            "type": "node_end",
                            "node": node_name,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "duration_ms": 0,
                        }
                        yield f"data: {json.dumps(node_event)}\n\n"
                        await broadcast_event(node_event)

                        # Emit operation statuses as tool events
                        for op in node_update.get("operation_statuses", []):
                            event_type = "tool_result" if op["success"] else "tool_error"
                            tool_event = {
                                "type": event_type,
                                "tool": op["tool_name"],
                                "system": op["system"],
                                "success": op["success"],
                                "duration_ms": 0,
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                            }
                            if not op["success"] and op.get("error_message"):
                                tool_event["error"] = op["error_message"]
                            yield f"data: {json.dumps(tool_event)}\n\n"
                            await broadcast_event(tool_event)

                        final_state = node_update

                # Emit MCP warnings
                if final_state:
                    for op in final_state.get("operation_statuses", []):
                        if not op["success"] and "unavailable" in (op.get("error_message") or ""):
                            warn_event = {
                                "type": "mcp_warning",
                                "system": op["system"],
                                "message": f"{op['system']} unavailable, partial data shown",
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                            }
                            yield f"data: {json.dumps(warn_event)}\n\n"
                            await broadcast_event(warn_event)

                # Archive report if generated
                report_id = None
                download_url = None
                if final_state:
                    pdf_bytes = final_state.get("pdf_bytes")
                    report_meta = final_state.get("report_metadata") or {}
                    intent = final_state.get("intent", "read_report")
                    filename = report_meta.get("filename")

                    if pdf_bytes and filename:
                        try:
                            record = await archiver.archive(
                                db=db,
                                pdf_bytes=pdf_bytes,
                                filename=filename,
                                intent=intent,
                                trace_id=trace_id,
                                metadata=report_meta,
                            )
                            report_id = str(record.id)
                            download_url = ReportArchiver.get_download_url(record.id)
                            report_event = {
                                "type": "report_ready",
                                "report_id": report_id,
                                "download_url": download_url,
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                            }
                            yield f"data: {json.dumps(report_event)}\n\n"
                            await broadcast_event(report_event)
                        except Exception as exc:
                            logger.error("Report archival failed: %s", exc)

                    # Store trace log
                    node_log = final_state.get("node_execution_log", [])
                    if node_log:
                        trace_store[trace_id] = node_log

                # Final agent message
                if final_state and final_state.get("messages"):
                    last_msg = final_state["messages"][-1]
                    content = getattr(last_msg, "content", str(last_msg))
                    if download_url:
                        content += f"\n\n📄 [Download Report]({download_url})"
                    agent_event = {
                        "type": "agent_message",
                        "agent": "hub",
                        "content": content,
                        "report_id": report_id,
                        "download_url": download_url,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    yield f"data: {json.dumps(agent_event)}\n\n"
                    await broadcast_event(agent_event)

            except Exception as exc:
                logger.error("Graph execution error: %s", exc)
                error_event = {
                    "type": "error",
                    "message": str(exc),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                yield f"data: {json.dumps(error_event)}\n\n"
                await broadcast_event(error_event)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Thread-Id": thread_id,
        },
    )


@router.post("/chat/{thread_id}/resume", response_model=ResumeResponse)
async def resume_approval(
    thread_id: str,
    body: ResumeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ResumeResponse:
    """Resume a graph that is paused at a write-approval interrupt.

    Validates checkpoint_id for optimistic concurrency (409 if stale).
    Deletes the pending_approvals row after a successful resume.
    """
    if not settings.hub_mode_at_least("v6_hitl"):
        raise HTTPException(
            status_code=400,
            detail="HUB_MODE does not support HITL approvals. Set HUB_MODE=v6_hitl or higher.",
        )

    graph = request.app.state.graph
    checkpointer = getattr(request.app.state, "checkpointer", None)
    if checkpointer is None:
        raise HTTPException(status_code=503, detail="Checkpointer not available.")

    # --- Concurrent approval guard ---
    # Load the latest checkpoint and compare checkpoint_id from the request
    # against what is stored. If they don't match, another tab already resolved
    # this approval.
    config = {"configurable": {"thread_id": thread_id}}
    try:
        latest_checkpoint = await checkpointer.aget(config)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=f"Thread not found: {exc}") from exc

    if latest_checkpoint is None:
        raise HTTPException(status_code=404, detail="Thread not found.")

    stored_checkpoint_id = latest_checkpoint.get("id") or latest_checkpoint.get("checkpoint_id", "")
    if stored_checkpoint_id and body.checkpoint_id != stored_checkpoint_id:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "checkpoint_stale",
                "message": "This approval was already decided. Reload to see the current state.",
            },
        )

    # Build resume payload
    resume_payload: dict[str, Any] = {"decision": body.decision}
    if body.decision == "modify":
        if body.args is None:
            raise HTTPException(
                status_code=422,
                detail="args is required when decision=modify.",
            )
        resume_payload["args"] = body.args
    if body.reason:
        resume_payload["reason"] = body.reason

    from langgraph.types import Command

    try:
        await graph.ainvoke(Command(resume=resume_payload), config=config)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Resume failed for thread=%s", thread_id)
        raise HTTPException(status_code=500, detail=f"Resume failed: {exc}") from exc

    # Clean up the pending_approvals row
    try:
        await db.execute(
            sql_text(
                "DELETE FROM hub.pending_approvals "
                "WHERE thread_id = :tid AND checkpoint_id = :cid"
            ),
            {"tid": thread_id, "cid": body.checkpoint_id},
        )
        await db.commit()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to delete pending_approvals row: %s", exc)

    return ResumeResponse(
        thread_id=thread_id,
        decision=body.decision,
    )
