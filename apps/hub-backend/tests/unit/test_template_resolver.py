"""Unit tests for agents/template_resolver.py — T309 / T302 acceptance criteria.

Tests:
  - Simple field path resolution
  - Array index access
  - Nested path resolution
  - Full-string template preserves original type (not stringified)
  - Partial template stringifies
  - Missing field raises TemplateResolutionError
  - Failed step raises TemplateResolutionError
  - Out-of-range index raises TemplateResolutionError
  - Non-template values pass through unchanged
  - Dict and list values are walked recursively
"""

import pytest

from agents.template_resolver import resolve_args, TemplateResolutionError


def _result(step_index: int, data: dict) -> dict:
    """Helper to build a fake PlanStepResult dict."""
    return {
        "step_index": step_index,
        "tool_name": "test__tool",
        "success": True,
        "result": data,
        "resolved_args": {},
    }


def _failed_result(step_index: int) -> dict:
    return {
        "step_index": step_index,
        "tool_name": "test__tool",
        "success": False,
        "error_message": "Tool failed",
        "result": None,
        "resolved_args": {},
    }


# ── Pass-through (no templates) ───────────────────────────────────────────────

def test_no_template_passthrough():
    args = {"name": "Acme Corp", "revenue": 2_500_000, "active": True}
    result = resolve_args(args, [])
    assert result == args


def test_none_value_passthrough():
    args = {"key": None}
    assert resolve_args(args, []) == {"key": None}


def test_integer_passthrough():
    args = {"count": 42}
    assert resolve_args(args, []) == {"count": 42}


# ── Simple field resolution ───────────────────────────────────────────────────

def test_simple_field():
    results = [_result(0, {"account_id": "A001", "name": "Acme"})]
    args = {"id": "{{$step0.account_id}}"}
    assert resolve_args(args, results) == {"id": "A001"}


def test_full_string_preserves_type_int():
    """A full-string template {{$step0.count}} should return an int, not '42'."""
    results = [_result(0, {"count": 42})]
    resolved = resolve_args({"n": "{{$step0.count}}"}, results)
    assert resolved["n"] == 42
    assert isinstance(resolved["n"], int)


def test_full_string_preserves_type_list():
    """A full-string template pointing to a list should return the list."""
    results = [_result(0, {"items": [1, 2, 3]})]
    resolved = resolve_args({"ids": "{{$step0.items}}"}, results)
    assert resolved["ids"] == [1, 2, 3]


def test_partial_template_stringifies():
    """Partial template 'Account-{{$step0.id}}' should always produce a string."""
    results = [_result(0, {"id": 42})]
    resolved = resolve_args({"key": "Account-{{$step0.id}}"}, results)
    assert resolved["key"] == "Account-42"
    assert isinstance(resolved["key"], str)


# ── Nested path resolution ────────────────────────────────────────────────────

def test_nested_path():
    results = [_result(0, {"user": {"id": "U001", "name": "Alice"}})]
    resolved = resolve_args({"user_id": "{{$step0.user.id}}"}, results)
    assert resolved["user_id"] == "U001"


def test_array_index():
    results = [_result(0, {"items": [{"id": "I001"}, {"id": "I002"}]})]
    resolved = resolve_args({"first": "{{$step0.items[0].id}}"}, results)
    assert resolved["first"] == "I001"


def test_array_index_second_element():
    results = [_result(0, {"items": [{"id": "I001"}, {"id": "I002"}]})]
    resolved = resolve_args({"second": "{{$step0.items[1].id}}"}, results)
    assert resolved["second"] == "I002"


def test_deep_nested_path():
    results = [_result(0, {"a": {"b": {"c": {"d": "found_it"}}}})]
    resolved = resolve_args({"val": "{{$step0.a.b.c.d}}"}, results)
    assert resolved["val"] == "found_it"


# ── Multi-step references ─────────────────────────────────────────────────────

def test_reference_different_steps():
    results = [
        _result(0, {"account_id": "A001"}),
        _result(1, {"opportunity_id": "OPP002"}),
    ]
    resolved = resolve_args(
        {"acct": "{{$step0.account_id}}", "opp": "{{$step1.opportunity_id}}"},
        results,
    )
    assert resolved == {"acct": "A001", "opp": "OPP002"}


def test_multiple_templates_in_one_string():
    results = [
        _result(0, {"first": "Hello"}),
        _result(1, {"second": "World"}),
    ]
    resolved = resolve_args({"msg": "{{$step0.first}}-{{$step1.second}}"}, results)
    assert resolved["msg"] == "Hello-World"


# ── Recursive walk ────────────────────────────────────────────────────────────

def test_nested_dict_resolved():
    results = [_result(0, {"id": "X"})]
    args = {"outer": {"inner": "{{$step0.id}}"}}
    resolved = resolve_args(args, results)
    assert resolved["outer"]["inner"] == "X"


def test_list_of_templates_resolved():
    results = [_result(0, {"a": 1, "b": 2})]
    args = {"vals": ["{{$step0.a}}", "{{$step0.b}}"]}
    resolved = resolve_args(args, results)
    assert resolved["vals"] == [1, 2]


# ── Error cases ───────────────────────────────────────────────────────────────

def test_missing_step_raises():
    """Referencing a step that hasn't executed raises TemplateResolutionError."""
    results = [_result(0, {"id": "X"})]
    with pytest.raises(TemplateResolutionError, match="step 5"):
        resolve_args({"id": "{{$step5.id}}"}, results)


def test_failed_step_raises():
    """Referencing a failed step raises TemplateResolutionError."""
    results = [_failed_result(0)]
    with pytest.raises(TemplateResolutionError, match="failed"):
        resolve_args({"id": "{{$step0.id}}"}, results)


def test_missing_field_raises():
    results = [_result(0, {"name": "Alice"})]
    with pytest.raises(TemplateResolutionError, match="nonexistent"):
        resolve_args({"x": "{{$step0.nonexistent}}"}, results)


def test_index_out_of_range_raises():
    results = [_result(0, {"items": [1, 2]})]
    with pytest.raises(TemplateResolutionError, match="out of range"):
        resolve_args({"x": "{{$step0.items[5]}}"}, results)


def test_non_dict_field_access_raises():
    results = [_result(0, {"value": 42})]
    with pytest.raises(TemplateResolutionError, match="dict"):
        resolve_args({"x": "{{$step0.value.nested}}"}, results)


def test_non_list_index_access_raises():
    results = [_result(0, {"value": {"key": "v"}})]
    with pytest.raises(TemplateResolutionError, match="list"):
        resolve_args({"x": "{{$step0.value[0]}}"}, results)
