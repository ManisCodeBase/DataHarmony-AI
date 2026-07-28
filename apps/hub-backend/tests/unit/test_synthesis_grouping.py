"""Unit tests for Wave 4 synthesis models and grouping logic — T405.

Tests:
  - SynthesisFindings.is_empty property
  - SynthesisFindings.summary_counts property
  - _group_outputs_by_system: correct grouping
  - _group_outputs_by_system: skips failed outputs
  - _group_outputs_by_system: skips unknown/hub systems
  - Single-system → node should skip synthesis
  - Multi-system → node should proceed
  - Correlation, Anomaly, RiskFlag, Recommendation models validate correctly
"""

import pytest
from agents.synthesis_models import (
    SynthesisFindings,
    Correlation,
    Anomaly,
    RiskFlag,
    Recommendation,
)
from agents.synthesis import _group_outputs_by_system


# ── SynthesisFindings ──────────────────────────────────────────────────────────

def test_empty_findings_is_empty():
    f = SynthesisFindings()
    assert f.is_empty is True


def test_non_empty_findings_correlation():
    f = SynthesisFindings(correlations=[
        Correlation(
            systems=["salesforce", "workday"],
            join_key="employee_id",
            finding="Assigned reps for 3 open opportunities are on Workday leave.",
        )
    ])
    assert f.is_empty is False


def test_non_empty_findings_risk_flag():
    f = SynthesisFindings(risk_flags=[
        RiskFlag(
            title="Revenue at risk",
            description="Opportunities worth $2M have reps on leave.",
            systems_involved=["salesforce", "workday"],
            severity="high",
        )
    ])
    assert f.is_empty is False


def test_summary_counts_empty():
    f = SynthesisFindings()
    counts = f.summary_counts
    assert counts == {
        "correlation_count":    0,
        "anomaly_count":        0,
        "risk_flag_count":      0,
        "recommendation_count": 0,
    }


def test_summary_counts_populated():
    f = SynthesisFindings(
        correlations=[Correlation(systems=["a", "b"], join_key="id", finding="x")],
        risk_flags=[
            RiskFlag(title="t", description="d", systems_involved=["a"], severity="high"),
            RiskFlag(title="t2", description="d2", systems_involved=["b"], severity="low"),
        ],
    )
    counts = f.summary_counts
    assert counts["correlation_count"] == 1
    assert counts["risk_flag_count"] == 2
    assert counts["anomaly_count"] == 0


# ── Correlation validation ─────────────────────────────────────────────────────

def test_correlation_requires_min_two_systems():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Correlation(systems=["only_one"], join_key="id", finding="x")


def test_correlation_valid():
    c = Correlation(
        systems=["salesforce", "jira"],
        join_key="account_id",
        matched_ids=["A001", "A002"],
        finding="Accounts with open Jira issues.",
    )
    assert len(c.systems) == 2


# ── Anomaly validation ────────────────────────────────────────────────────────

def test_anomaly_valid():
    a = Anomaly(
        system="sap",
        entity_id="M001",
        field="quantity",
        value="-5",
        expected=">= 0",
        severity="medium",
    )
    assert a.severity == "medium"


def test_anomaly_invalid_severity():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Anomaly(
            system="sap", entity_id="M001", field="qty",
            value="x", expected="y", severity="critical",  # invalid
        )


# ── RiskFlag validation ────────────────────────────────────────────────────────

def test_risk_flag_valid():
    r = RiskFlag(
        title="At-risk deals",
        description="3 opportunities assigned to reps on leave.",
        systems_involved=["salesforce", "workday"],
        severity="high",
    )
    assert r.severity == "high"


# ── Recommendation validation ──────────────────────────────────────────────────

def test_recommendation_valid():
    rec = Recommendation(
        title="Reassign at-risk opportunities",
        action="Contact sales manager to reassign the 3 affected opportunities.",
        priority="high",
    )
    assert rec.priority == "high"


# ── _group_outputs_by_system ──────────────────────────────────────────────────

def _output(system: str, tool: str, success: bool = True) -> dict:
    return {
        "tool": tool,
        "system": system,
        "success": success,
        "result": {"items": [{"id": "X001"}]},
    }


def test_grouping_by_system():
    outputs = [
        _output("salesforce", "salesforce__list_accounts"),
        _output("workday",    "workday__list_employees"),
        _output("salesforce", "salesforce__list_opportunities"),
    ]
    grouped = _group_outputs_by_system(outputs)
    assert set(grouped.keys()) == {"salesforce", "workday"}
    assert len(grouped["salesforce"]) == 2
    assert len(grouped["workday"]) == 1


def test_grouping_skips_failed_outputs():
    outputs = [
        _output("salesforce", "salesforce__list_accounts", success=False),
        _output("workday",    "workday__list_employees"),
    ]
    grouped = _group_outputs_by_system(outputs)
    # salesforce was failed, so only workday appears
    assert "salesforce" not in grouped
    assert "workday" in grouped


def test_grouping_skips_hub_system():
    outputs = [
        _output("hub",        "hub__internal"),
        _output("salesforce", "salesforce__list_accounts"),
    ]
    grouped = _group_outputs_by_system(outputs)
    assert "hub" not in grouped
    assert "salesforce" in grouped


def test_grouping_skips_unknown_system():
    outputs = [
        _output("unknown",    "unknown__tool"),
        _output("workday",    "workday__list_employees"),
    ]
    grouped = _group_outputs_by_system(outputs)
    assert "unknown" not in grouped


# ── Synthesis skip condition (FR-403) ─────────────────────────────────────────

def test_single_system_should_skip():
    """Only 1 system in tool_outputs → synthesis must be skipped."""
    outputs = [_output("salesforce", "salesforce__list_accounts")]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) < 2  # condition for skip


def test_two_systems_should_proceed():
    """2+ systems in tool_outputs → synthesis should run."""
    outputs = [
        _output("salesforce", "salesforce__list_accounts"),
        _output("workday",    "workday__list_employees"),
    ]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) >= 2  # condition to run synthesis


def test_five_systems_should_proceed():
    outputs = [
        _output("salesforce", "salesforce__list_accounts"),
        _output("sap",        "sap__list_materials"),
        _output("workday",    "workday__list_employees"),
        _output("jira",       "jira__list_issues"),
        _output("local",      "local__get_org_chart"),
    ]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) == 5
