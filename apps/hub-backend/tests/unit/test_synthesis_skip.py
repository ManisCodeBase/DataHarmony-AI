"""Unit test: synthesis is skipped for single-system queries — T405 (FR-403).

Verifies that `_group_outputs_by_system` correctly identifies when only one
system is represented in tool_outputs, which triggers the early-return path
in synthesis_node (no LLM call, empty findings returned).
"""

from agents.synthesis_models import SynthesisFindings
from agents.synthesis import _group_outputs_by_system


def _out(system: str, success: bool = True) -> dict:
    return {"tool": f"{system}__list", "system": system, "success": success, "result": {}}


# ── Single-system queries ──────────────────────────────────────────────────────

def test_empty_outputs_is_single_system():
    grouped = _group_outputs_by_system([])
    assert len(grouped) < 2


def test_single_system_salesforce():
    outputs = [
        _out("salesforce"),
        _out("salesforce"),  # same system, multiple tools
    ]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) == 1


def test_single_system_after_filtering_failed():
    outputs = [
        _out("salesforce"),
        _out("workday", success=False),  # failed → excluded
    ]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) == 1
    assert "salesforce" in grouped


def test_all_failed_results_in_single_system():
    outputs = [_out("salesforce", success=False)]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) == 0


# ── Multi-system queries ───────────────────────────────────────────────────────

def test_two_systems_count():
    outputs = [_out("salesforce"), _out("sap")]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) == 2


def test_two_systems_with_one_failed_still_qualifies():
    """If 2 systems have at least one success each, synthesis should run."""
    outputs = [
        _out("salesforce"),
        _out("salesforce", success=False),  # failed but system still represented
        _out("workday"),
    ]
    grouped = _group_outputs_by_system(outputs)
    assert len(grouped) == 2  # both systems present via successful outputs


# ── SynthesisFindings identity tests ──────────────────────────────────────────

def test_empty_findings_model_dump():
    f = SynthesisFindings()
    d = f.model_dump()
    assert d["correlations"] == []
    assert d["anomalies"] == []
    assert d["risk_flags"] == []
    assert d["recommendations"] == []


def test_findings_from_model_validate_roundtrip():
    """model_dump → model_validate round-trip preserves is_empty."""
    f = SynthesisFindings()
    d = f.model_dump()
    restored = SynthesisFindings.model_validate(d)
    assert restored.is_empty is True
