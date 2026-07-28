"""Conversation management endpoints — Wave 1 (Persistent Memory).

Endpoints:
  GET    /api/conversations            — list threads with last activity
  GET    /api/conversations/{thread_id} — get full checkpoint history for a thread
  DELETE /api/conversations/{thread_id} — purge thread + all LangGraph checkpoints
"""

import logging
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, delete, text as sql_text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Conversation
from schemas import ConversationResponse, ConversationListResponse
from settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Conversations"])


def _guard_v6_memory() -> None:
    """Raise 400 if the conversation endpoints are not active for current HUB_MODE."""
    if not settings.hub_mode_at_least("v6_memory"):
        raise HTTPException(
            status_code=400,
            detail="Conversation persistence requires HUB_MODE=v6_memory or higher.",
        )


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> ConversationListResponse:
    """List persisted conversation threads, most recently active first."""
    _guard_v6_memory()

    result = await db.execute(
        select(Conversation)
        .order_by(Conversation.last_activity.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = result.scalars().all()

    count_result = await db.execute(
        sql_text("SELECT COUNT(*) FROM hub.conversations")
    )
    total = count_result.scalar_one()

    return ConversationListResponse(
        conversations=[
            ConversationResponse(
                thread_id=row.thread_id,
                title=row.title,
                turn_count=row.turn_count,
                last_activity=row.last_activity,
                created_at=row.created_at,
                has_pending_approval=row.pending_approval_expires_at is not None,
            )
            for row in rows
        ],
        total=total,
    )


@router.get("/conversations/{thread_id}")
async def get_conversation(
    thread_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Return the conversation row + message history from the latest checkpoint."""
    _guard_v6_memory()

    result = await db.execute(
        select(Conversation).where(Conversation.thread_id == uuid.UUID(thread_id))
    )
    conversation = result.scalar_one_or_none()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    # Retrieve message history from the checkpointer if available
    messages: list[dict[str, Any]] = []
    checkpointer = getattr(request.app.state, "checkpointer", None)
    if checkpointer is not None:
        try:
            config = {"configurable": {"thread_id": thread_id}}
            checkpoint = await checkpointer.aget(config)
            if checkpoint:
                channel_values = checkpoint.get("channel_values", {})
                raw_messages = channel_values.get("messages", [])
                messages = [
                    {
                        "role": getattr(m, "type", "unknown"),
                        "content": getattr(m, "content", str(m)),
                    }
                    for m in raw_messages
                ]
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not load checkpoint messages for %s: %s", thread_id, exc)

    return {
        "thread_id": str(conversation.thread_id),
        "title": conversation.title,
        "turn_count": conversation.turn_count,
        "last_activity": conversation.last_activity.isoformat(),
        "created_at": conversation.created_at.isoformat(),
        "messages": messages,
    }


@router.delete("/conversations/{thread_id}", status_code=204)
async def delete_conversation(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Purge a conversation thread and all associated LangGraph checkpoints."""
    _guard_v6_memory()

    result = await db.execute(
        select(Conversation).where(Conversation.thread_id == uuid.UUID(thread_id))
    )
    conversation = result.scalar_one_or_none()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    # Delete LangGraph checkpoint tables (owned by LangGraph, not our ORM models)
    for table in (
        "langgraph_checkpoint_blobs",
        "langgraph_checkpoint_writes",
        "langgraph_checkpoints",
    ):
        await db.execute(
            sql_text(f"DELETE FROM hub.{table} WHERE thread_id = :tid"),
            {"tid": thread_id},
        )

    # Delete the pending_approvals row if any
    await db.execute(
        sql_text("DELETE FROM hub.pending_approvals WHERE thread_id = :tid"),
        {"tid": thread_id},
    )

    # Delete the conversation row
    await db.execute(
        delete(Conversation).where(Conversation.thread_id == uuid.UUID(thread_id))
    )

    await db.commit()
    logger.info("Purged conversation thread=%s", thread_id)
