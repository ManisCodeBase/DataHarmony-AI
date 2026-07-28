"""Integration test: 3-step chained plan execution — T309.

Tests that a plan where step 2 args reference step 1 output and step 3 args
reference step 2 output resolves correctly end-to-end through the
template resolver.

This is a pure template resolution test (no LLM, no MCP tools needed).
The full E2E test with live graph + PostgreSQL is in tests/e2e/.
"""

import pytest

from agents.plan_models import Plan, PlanStep, PlanStepResult
from agents.template_resolver import resolve_args


# ── 3-step chained plan: account → opportunity → activity ─────────────────────

CHAINED_PLAN_DATA = {
    "goal": "List accounts, then find opportunities for the first account, then log activity",
    "steps": [
        {
            "index": 0,
            "tool_name": "salesforce__list_accounts",
            "system": "salesforce",
            "operation": "read",
            "args_template": {},
            "depends_on": [],
            "reasoning": "List all accounts to find the target",
        },
        {
            "index": 1,
            "tool_name": "salesforce__get_account",
            "system": "salesforce",
            "operation": "read",
            "args_template": {"account_id": "{{$step0.items[0].id}}"},
            "depends_on": [0],
            "reasoning": "Get details for the first account",
        },
        {
            "index": 2,
            "tool_name": "salesforce__log_activity",
            "system": "salesforce",
            "operation": "create",
            "args_template": {
                "account_id": "{{$step1.id}}",
                "subject": "Follow-up for {{$step1.name}}",
            },
            "depends_on": [1],
            "reasoning": "Log a follow-up activity for the account found in step 1",
        },
    ],
}


def test_chained_plan_validates():
    """The chained plan must pass DAG validation."""
    plan = Plan(**CHAINED_PLAN_DATA)
    assert len(plan.steps) == 3
    assert plan.steps[2].depends_on == [1]


def test_step1_resolves_from_step0_output():
    """Step 1 args reference step 0 result items[0].id."""
    step0_result = PlanStepResult(
        step_index=0,
        tool_name="salesforce__list_accounts",
        success=True,
        result={"items": [{"id": "A001", "name": "Acme"}, {"id": "A002", "name": "Beta"}]},
    ).model_dump()

    plan = Plan(**CHAINED_PLAN_DATA)
    step1 = plan.step_at(1)

    resolved = resolve_args(step1.args_template, [step0_result])
    assert resolved["account_id"] == "A001"


def test_step2_resolves_from_step1_output():
    """Step 2 args reference step 1 result for account_id and name."""
    step0_result = PlanStepResult(
        step_index=0,
        tool_name="salesforce__list_accounts",
        success=True,
        result={"items": [{"id": "A001", "name": "Acme"}]},
    ).model_dump()

    step1_result = PlanStepResult(
        step_index=1,
        tool_name="salesforce__get_account",
        success=True,
        result={"id": "A001", "name": "Acme Corp", "industry": "Technology"},
    ).model_dump()

    plan = Plan(**CHAINED_PLAN_DATA)
    step2 = plan.step_at(2)

    resolved = resolve_args(step2.args_template, [step0_result, step1_result])
    assert resolved["account_id"] == "A001"
    assert resolved["subject"] == "Follow-up for Acme Corp"


def test_full_3step_chain_resolves():
    """Complete chain: step 0 → step 1 → step 2 all resolve correctly."""
    step0_result = PlanStepResult(
        step_index=0,
        tool_name="salesforce__list_accounts",
        success=True,
        result={"items": [{"id": "A001", "name": "Acme"}]},
    ).model_dump()

    step1_result = PlanStepResult(
        step_index=1,
        tool_name="salesforce__get_account",
        success=True,
        result={"id": "A001", "name": "Acme Corp Ltd"},
    ).model_dump()

    all_results = [step0_result, step1_result]

    plan = Plan(**CHAINED_PLAN_DATA)

    # Verify step 1 args resolve
    step1_args = resolve_args(plan.step_at(1).args_template, [step0_result])
    assert step1_args["account_id"] == "A001"

    # Verify step 2 args resolve using both previous results
    step2_args = resolve_args(plan.step_at(2).args_template, all_results)
    assert step2_args["account_id"] == "A001"
    assert "Acme Corp Ltd" in step2_args["subject"]


def test_chain_fails_gracefully_when_step1_failed():
    """Step 2 should raise TemplateResolutionError if step 1 failed."""
    from agents.template_resolver import TemplateResolutionError

    step0_result = PlanStepResult(
        step_index=0,
        tool_name="salesforce__list_accounts",
        success=True,
        result={"items": [{"id": "A001"}]},
    ).model_dump()

    step1_result = PlanStepResult(
        step_index=1,
        tool_name="salesforce__get_account",
        success=False,
        error_message="Network error",
    ).model_dump()

    plan = Plan(**CHAINED_PLAN_DATA)

    with pytest.raises(TemplateResolutionError, match="failed"):
        resolve_args(plan.step_at(2).args_template, [step0_result, step1_result])
