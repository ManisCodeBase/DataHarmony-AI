"""Template resolver: substitutes `{{$stepN.field.path[0]}}` references in plan step args.

Syntax:
  {{$step0}}                    → entire result dict of step 0
  {{$step0.items}}              → result["items"]
  {{$step0.items[0]}}           → result["items"][0]
  {{$step0.items[0].id}}        → result["items"][0]["id"]
  "prefix-{{$step0.id}}-suffix" → string interpolation

Rules:
  - Full-string templates (`"{{$step0.field}}"`) return the resolved value WITH type preserved
    (e.g. an int stays an int, a list stays a list).
  - Partial templates (`"prefix-{{$step0.id}}"`) are always stringified.
  - Templates referencing a FAILED step raise `TemplateResolutionError`.
  - Missing fields raise `TemplateResolutionError` (not KeyError) with a clear message.

Spec ref: FR-302 (Wave 3)
Task: T302 (Wave 3 — Plan-and-Execute)
"""

import re
from typing import Any


class TemplateResolutionError(ValueError):
    """Raised when a template expression cannot be resolved."""


# Matches a FULL string like "{{$step0.items[0].id}}"
_FULL = re.compile(
    r'^\{\{\$step(\d+)((?:\.[a-zA-Z_][a-zA-Z0-9_]*|\[\d+\])*)\}\}$'
)

# Matches ANY template within a larger string
_ANY = re.compile(
    r'\{\{\$step(\d+)((?:\.[a-zA-Z_][a-zA-Z0-9_]*|\[\d+\])*)\}\}'
)

# Tokenises a path string like ".items[0].id" into [("items",""), ("","[0]"), ("id","")]
_PATH_TOKEN = re.compile(r'\.([a-zA-Z_][a-zA-Z0-9_]*)|(\[\d+\])')


def resolve_args(
    args_template: dict[str, Any],
    step_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Recursively resolve all template references in an args dict.

    Args:
        args_template: the raw args dict from a PlanStep (may contain template strings)
        step_results:  list of PlanStepResult.model_dump() dicts, one per completed step

    Returns:
        A new dict with all template strings replaced by their resolved values.

    Raises:
        TemplateResolutionError: if a reference cannot be resolved
    """
    return _walk(args_template, step_results)


def _walk(obj: Any, results: list[dict[str, Any]]) -> Any:
    if isinstance(obj, str):
        return _resolve_string(obj, results)
    if isinstance(obj, dict):
        return {k: _walk(v, results) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_walk(v, results) for v in obj]
    return obj  # int, float, bool, None — pass through


def _resolve_string(s: str, results: list[dict[str, Any]]) -> Any:
    # Full match: entire string is one template → preserve resolved type
    full_m = _FULL.match(s)
    if full_m:
        step_idx = int(full_m.group(1))
        path = full_m.group(2)
        return _get_value(results, step_idx, path)

    # Partial match: substitute template(s) inside a larger string
    def _replace(m: re.Match) -> str:
        step_idx = int(m.group(1))
        path = m.group(2)
        return str(_get_value(results, step_idx, path))

    return _ANY.sub(_replace, s)


def _get_value(
    results: list[dict[str, Any]],
    step_idx: int,
    path: str,
) -> Any:
    """Navigate into a step result dict using a dotted/bracketed path."""
    if step_idx >= len(results):
        raise TemplateResolutionError(
            f"Template references step {step_idx} but only {len(results)} step(s) have completed."
        )

    step_result = results[step_idx]

    if not step_result.get("success", False):
        raise TemplateResolutionError(
            f"Template references step {step_idx} which failed: "
            f"{step_result.get('error_message', 'unknown error')}"
        )

    # Start navigation from the 'result' sub-dict (the actual tool output)
    current: Any = step_result.get("result") or step_result

    if not path:
        return current

    for field_m, idx_m in _PATH_TOKEN.findall(path):
        if field_m:
            if not isinstance(current, dict):
                raise TemplateResolutionError(
                    f"Expected dict at .{field_m} in step {step_idx} path '{path}', "
                    f"got {type(current).__name__}"
                )
            if field_m not in current:
                raise TemplateResolutionError(
                    f"Field '{field_m}' not found in step {step_idx} result. "
                    f"Available keys: {list(current.keys())[:10]}"
                )
            current = current[field_m]
        elif idx_m:
            idx = int(idx_m[1:-1])
            if not isinstance(current, list):
                raise TemplateResolutionError(
                    f"Expected list at {idx_m} in step {step_idx} path '{path}', "
                    f"got {type(current).__name__}"
                )
            if idx >= len(current):
                raise TemplateResolutionError(
                    f"Index {idx} is out of range (list length {len(current)}) "
                    f"in step {step_idx} path '{path}'"
                )
            current = current[idx]

    return current
