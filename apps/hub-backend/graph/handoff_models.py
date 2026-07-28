"""Handoff record model for supervisor→worker dispatch tracking.

Spec ref: data-model.md §2.4
Task: T503 (Wave 5 — Supervisor/Workers)
"""

from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class HandoffRecord(BaseModel):
    """A single supervisor→worker dispatch record.

    One record is created when the supervisor calls a worker.
    `ended_at` and `result_summary` are filled when the worker returns.
    Stored in `state['handoff_history']` (list of model_dump() dicts).
    """

    from_agent: str = Field(
        ...,
        description="Name of the dispatching agent (always 'supervisor').",
    )
    to_agent: str = Field(
        ...,
        description="Name of the worker agent, e.g. 'salesforce_agent'.",
    )
    sub_question: str = Field(
        ...,
        description="Focused sub-question the supervisor sent to the worker.",
    )
    started_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
    )
    ended_at: Optional[str] = None
    result_summary: Optional[str] = Field(
        default=None,
        description="Brief summary of what the worker found (max 300 chars).",
        max_length=300,
    )
    success: Optional[bool] = None


def check_handoff_cap(handoff_count: int, max_handoffs: int) -> bool:
    """Return True if another handoff is allowed; False if cap has been reached.

    Called by the supervisor before dispatching to ensure deterministic enforcement
    of MAX_HANDOFFS_PER_TURN (never delegated to the LLM).
    """
    return handoff_count < max_handoffs
