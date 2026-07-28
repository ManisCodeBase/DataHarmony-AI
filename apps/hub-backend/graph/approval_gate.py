"""Write approval gate — interrupts graph execution for human approval of write tools.

This module provides:
  gate_write_tool_call()  — called per-tool inside data_gathering (Wave 2)
                             and inside executor_node (Wave 3 plan-execute)

Behaviour per tool kind (authoritative source: graph/tool_registry.py):
  read / ping → pass through immediately, never interrupted
  write        → interrupt() called; returns the resume value (ApprovalDecision dict)

Constitution principle: The gate is STRUCTURAL — never controlled by LLM logic,
never bypassable via prompt injection.

Task: T202 (Wave 2 — HITL)
"""

import logging
from typing import Any, Optional

from langgraph.types import interrupt

from graph.approval_models import ApprovalRequest
from graph.diff_preview import build_diff_preview, format_human_summary
from graph.tool_registry import get_operation, is_write_tool, get_write_suboperation

logger = logging.getLogger(__name__)


def gate_write_tool_call(
    tool_name: str,
    tool_args: dict[str, Any],
    thread_id: Optional[str] = None,
    current_entity: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Gate a single tool call through the HITL approval flow.

    For READ and PING tools: returns immediately with decision="auto_approved".
    For WRITE tools: calls interrupt() which pauses the graph and returns
    the value passed via Command(resume=...) when the user decides.

    Returns a decision dict:
      {"decision": "approve"}            — proceed with original args
      {"decision": "reject", "reason": ...} — skip this tool
      {"decision": "modify", "args": {...}} — proceed with modified args
      {"decision": "timeout"}             — auto-rejected after 15 min
      {"decision": "auto_approved"}       — read/ping, no interruption

    Raises:
        ValueError: if tool_name is not in the registry (unknown tool)
    """
    operation = get_operation(tool_name)   # raises ValueError for unknown tools

    if operation in ("read", "ping"):
        return {"decision": "auto_approved"}

    # --- WRITE TOOL — interrupt for human approval ---
    system = tool_name.split("__")[0] if "__" in tool_name else "unknown"
    sub_operation = get_write_suboperation(tool_name)  # "create", "update", or "delete"
    diff = build_diff_preview(sub_operation, tool_args, current_entity)
    summary = format_human_summary(tool_name, sub_operation, tool_args)

    approval_request = ApprovalRequest(
        tool_name=tool_name,
        system=system,  # type: ignore[arg-type]
        operation=sub_operation,  # type: ignore[arg-type]
        tool_args=tool_args,
        diff_preview=diff,
        human_summary=summary,
        thread_id=thread_id,
    )

    logger.info(
        "Interrupting for approval: tool=%s system=%s thread=%s",
        tool_name, system, thread_id,
    )

    # interrupt() halts graph execution and persists the checkpoint.
    # It returns the value from Command(resume=...) when the user decides.
    decision: dict[str, Any] = interrupt(approval_request.model_dump())
    return decision


def apply_approval_decision(
    decision: dict[str, Any],
    original_args: dict[str, Any],
) -> tuple[bool, dict[str, Any]]:
    """Interpret an approval decision and return (should_execute, final_args).

    Args:
        decision:      the dict returned by gate_write_tool_call()
        original_args: the original tool_args before any modification

    Returns:
        (True, args)  — proceed; args may be original or modified
        (False, {})   — skip this tool call (rejected or timed out)
    """
    action = decision.get("decision", "reject")

    if action == "auto_approved":
        return True, original_args

    if action == "approve":
        return True, original_args

    if action == "modify":
        modified = decision.get("args")
        if not isinstance(modified, dict):
            logger.warning("modify decision missing args dict, treating as approve")
            return True, original_args
        return True, modified

    # reject, timeout, or unknown
    reason = decision.get("reason", action)
    logger.info("Write tool skipped: %s", reason)
    return False, {}
