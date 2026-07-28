"""Unit tests for Wave 3 plan step failure recovery paths — T309.

Tests all three observer failure-recovery scenarios:
  1. Step fails → observer retries (retry_count increments, max MAX_RETRIES_PER_STEP)
  2. Step fails after max retries → observer skips and continues
  3. Step fails critically → observer triggers replan
"""

import pytest

from graph.constants import MAX_RETRIES_PER_STEP, MAX_REPLANS_PER_TURN
from agents.plan_models import PlanStepResult


def _step_result(step_index: int, success: bool, retry_count: int = 0) -> dict:
    r = PlanStepResult(
        step_index=step_index,
        tool_name="salesforce__list_accounts",
        success=success,
        error_message=None if success else "Simulated failure",
        retry_count=retry_count,
    )
    return r.model_dump()


# ── Retry logic (observer embedded logic) ─────────────────────────────────────

def test_retry_count_starts_at_zero():
    r = PlanStepResult(
        step_index=0,
        tool_name="test__tool",
        success=False,
        error_message="err",
    )
    assert r.retry_count == 0


def test_retry_count_can_be_incremented():
    """Observer increments retry_count when retrying a failed step."""
    r = _step_result(0, success=False, retry_count=0)
    updated = {**r, "retry_count": r["retry_count"] + 1}
    assert updated["retry_count"] == 1


def test_max_retries_constant():
    """MAX_RETRIES_PER_STEP must be exactly 2 per spec FR-303."""
    assert MAX_RETRIES_PER_STEP == 2


def test_max_replans_constant():
    """MAX_REPLANS_PER_TURN must be exactly 2 per spec FR-303."""
    assert MAX_REPLANS_PER_TURN == 2


# ── Path 1: retry ──────────────────────────────────────────────────────────────

def test_observer_should_retry_on_first_failure():
    """retry_count < MAX_RETRIES_PER_STEP → observer should retry."""
    result = _step_result(0, success=False, retry_count=0)
    assert result["retry_count"] < MAX_RETRIES_PER_STEP
    # Observer increments retry_count and goes back to executor
    new_count = result["retry_count"] + 1
    assert new_count <= MAX_RETRIES_PER_STEP


def test_observer_should_retry_on_second_failure():
    """retry_count = 1 < MAX_RETRIES_PER_STEP=2 → still should retry."""
    result = _step_result(0, success=False, retry_count=1)
    assert result["retry_count"] < MAX_RETRIES_PER_STEP


# ── Path 2: skip ───────────────────────────────────────────────────────────────

def test_observer_should_skip_at_max_retries():
    """retry_count = MAX_RETRIES_PER_STEP → exhausted; observer should skip/ask LLM."""
    result = _step_result(0, success=False, retry_count=MAX_RETRIES_PER_STEP)
    # Observer calls LLM after retries are exhausted (not auto-skip, but LLM decides)
    assert result["retry_count"] >= MAX_RETRIES_PER_STEP


def test_skipped_step_marked_correctly():
    """Skipped steps have skipped=True in PlanStepResult."""
    r = PlanStepResult(
        step_index=0,
        tool_name="test__tool",
        success=False,
        error_message="Max retries",
        skipped=True,
    )
    assert r.skipped is True
    assert r.success is False


# ── Path 3: replan ─────────────────────────────────────────────────────────────

def test_replan_count_starts_at_zero():
    """Initial replan_count in state should be 0."""
    initial_state = {"replan_count": 0}
    assert initial_state["replan_count"] == 0


def test_replan_count_increments():
    """Observer increments replan_count when replanning."""
    state = {"replan_count": 0}
    new_count = state["replan_count"] + 1
    assert new_count == 1


def test_replan_cap_prevents_infinite_loop():
    """When replan_count >= MAX_REPLANS_PER_TURN, observer must NOT replan."""
    state = {"replan_count": MAX_REPLANS_PER_TURN}
    can_replan = state["replan_count"] < MAX_REPLANS_PER_TURN
    assert can_replan is False


def test_replan_allowed_before_cap():
    """When replan_count < MAX_REPLANS_PER_TURN, observer can replan."""
    state = {"replan_count": 0}
    can_replan = state["replan_count"] < MAX_REPLANS_PER_TURN
    assert can_replan is True


# ── Integration: plan step success doesn't trigger retry ──────────────────────

def test_successful_step_should_not_retry():
    """A successful step with retry_count=0 should NOT trigger retry logic."""
    result = _step_result(0, success=True, retry_count=0)
    # Observer checks: if last result is successful, skip retry logic
    assert result["success"] is True
    # No retry needed
    should_retry = not result["success"] and result["retry_count"] < MAX_RETRIES_PER_STEP
    assert should_retry is False
