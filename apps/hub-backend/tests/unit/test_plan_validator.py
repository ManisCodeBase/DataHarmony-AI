"""Unit tests for agents/plan_models.py — T309 / T301 acceptance criteria.

Tests:
  - Plan step DAG validator rejects cycles
  - Plan step DAG validator rejects forward references
  - Max step count enforced (MAX_PLAN_STEPS)
  - Empty plan rejected
  - Valid plan passes validation
  - step_at() raises KeyError for missing index
"""

import pytest
from pydantic import ValidationError

from agents.plan_models import Plan, PlanStep, PlanStepResult
from graph.constants import MAX_PLAN_STEPS


def _make_step(index: int, depends_on: list[int] | None = None) -> dict:
    return {
        "index": index,
        "tool_name": f"salesforce__list_accounts",
        "system": "salesforce",
        "operation": "read",
        "args_template": {},
        "depends_on": depends_on or [],
        "reasoning": f"Step {index}",
    }


# ── Valid plans ────────────────────────────────────────────────────────────────

def test_valid_single_step_plan():
    plan = Plan(goal="List accounts", steps=[PlanStep(**_make_step(0))])
    assert len(plan.steps) == 1


def test_valid_chained_plan():
    """Steps 1 and 2 depend on step 0 — valid DAG."""
    plan = Plan(
        goal="Multi-step",
        steps=[
            PlanStep(**_make_step(0)),
            PlanStep(**{**_make_step(1), "depends_on": [0]}),
            PlanStep(**{**_make_step(2), "depends_on": [0, 1]}),
        ],
    )
    assert len(plan.steps) == 3


def test_step_at_returns_correct_step():
    plan = Plan(goal="Test", steps=[PlanStep(**_make_step(0)), PlanStep(**_make_step(1))])
    assert plan.step_at(0).index == 0
    assert plan.step_at(1).index == 1


def test_step_at_raises_for_missing_index():
    plan = Plan(goal="Test", steps=[PlanStep(**_make_step(0))])
    with pytest.raises(KeyError):
        plan.step_at(99)


# ── Validation failures ────────────────────────────────────────────────────────

def test_empty_plan_rejected():
    with pytest.raises(ValidationError):
        Plan(goal="Empty", steps=[])


def test_plan_too_many_steps_rejected():
    """Hard cap: MAX_PLAN_STEPS enforced by Pydantic, not LLM."""
    # Create MAX_PLAN_STEPS valid steps (indices 0..9), then add a duplicate to make 11
    # The Plan.steps max_length=10 should reject 11 entries regardless of index validity
    valid_steps = [PlanStep(**_make_step(i)) for i in range(MAX_PLAN_STEPS)]
    extra = PlanStep(**_make_step(0))   # duplicate index 0 — that's fine for this test
    with pytest.raises(ValidationError, match="List should have at most"):
        Plan(goal="Too many steps", steps=valid_steps + [extra])


def test_exactly_max_steps_allowed():
    steps = [PlanStep(**_make_step(i)) for i in range(MAX_PLAN_STEPS)]
    plan = Plan(goal="Max steps", steps=steps)
    assert len(plan.steps) == MAX_PLAN_STEPS


def test_forward_reference_rejected():
    """Step 0 cannot depend on step 1 (forward ref)."""
    with pytest.raises(ValidationError, match="forward or self-dependency"):
        Plan(
            goal="Bad plan",
            steps=[
                PlanStep(**{**_make_step(0), "depends_on": [1]}),  # depends on future step!
                PlanStep(**_make_step(1)),
            ],
        )


def test_self_reference_rejected():
    """Step cannot depend on itself."""
    with pytest.raises(ValidationError, match="forward or self-dependency"):
        Plan(
            goal="Bad plan",
            steps=[PlanStep(**{**_make_step(0), "depends_on": [0]})],
        )


def test_nonexistent_dependency_rejected():
    """Step cannot depend on a step index that doesn't exist in the plan."""
    with pytest.raises(ValidationError, match="non-existent step"):
        Plan(
            goal="Bad plan",
            steps=[PlanStep(**{**_make_step(0), "depends_on": [5]})],
        )


def test_cycle_rejected():
    """Cyclic dependency 0→1→2→0 must be rejected."""
    # Build: step 2 depends on step 1, step 1 depends on step 0
    # Then try to add step 0 depending on step 2 (cycle)
    # Note: forward refs are already blocked, so true cycles require back-edges
    # which is a different case — both forward AND forward reference checks
    # actually prevent all cycles in a well-ordered index scheme.
    # This test verifies the non-existent dependency path covers indirect refs.
    with pytest.raises(ValidationError):
        Plan(
            goal="Cycle",
            steps=[
                PlanStep(**{**_make_step(0), "depends_on": [2]}),  # forward ref → rejected first
                PlanStep(**{**_make_step(1), "depends_on": [0]}),
                PlanStep(**{**_make_step(2), "depends_on": [1]}),
            ],
        )


# ── PlanStepResult ─────────────────────────────────────────────────────────────

def test_plan_step_result_defaults():
    r = PlanStepResult(
        step_index=0,
        tool_name="salesforce__list_accounts",
        success=True,
    )
    assert r.retry_count == 0
    assert r.skipped is False
    assert r.result is None


def test_plan_step_result_failure():
    r = PlanStepResult(
        step_index=1,
        tool_name="sap__update_inventory",
        success=False,
        error_message="Connection refused",
    )
    assert r.success is False
    assert "refused" in r.error_message
