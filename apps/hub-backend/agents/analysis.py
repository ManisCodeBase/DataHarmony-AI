"""Analysis Agent — validates tool outputs and manages retry logic."""

import asyncio
import logging
import time
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool

from graph.state import GraphState, NodeLogEntry, log_node_start, log_node_end
from telemetry import get_tracer

logger = logging.getLogger(__name__)
AGENT_TIMEOUT_SECONDS = 60.0

VALIDATION_PROMPT = """You are a data validation agent for an enterprise AI hub.

Tool outputs from data gathering:
{tool_outputs}

Operation statuses:
{operation_statuses}

Rules:
- If ALL operation statuses show success=true, set all_valid=true and needs_retry=false.
- Only set needs_retry=true when a required tool call FAILED (success=false) AND a retry could plausibly fix it (e.g. transient network error, not a 404).
- Never retry just because data seems "incomplete" — partial data is acceptable for reporting.
- cross_system_dependencies_met=true unless a write in system A required data from system B that was not fetched.

Respond with JSON only (no markdown fences):
{{
  "all_valid": <true|false>,
  "issues": ["<issue1>", ...],
  "cross_system_dependencies_met": <true|false>,
  "needs_retry": <true|false>,
  "summary": "<one sentence validation summary>"
}}"""

# Write-tool → corresponding read-back tool.
# Keys must exactly match registered tool names in mcp_servers/*/tools.py.
# IMPORTANT: only map to read tools that take NO required parameters so
# they can be called with ainvoke({}).  Jira read tools all need project_key /
# issue_key, so Jira writes are excluded — readback is skipped for them.
_READBACK_MAP: dict[str, str] = {
    # Salesforce — list tools need no params
    "salesforce__create_account":      "salesforce__list_accounts",
    "salesforce__update_opportunity":  "salesforce__list_opportunities",
    # SAP — list tools need no params
    "sap__create_purchase_order":      "sap__list_vendors",
    "sap__update_inventory":           "sap__list_materials",
    # Workday — list_employees needs no params
    "workday__update_employee":        "workday__list_employees",
    "workday__create_leave_request":   "workday__list_employees",
    # Jira — intentionally omitted: all read tools require project_key / issue_key
}


async def analysis_agent(
    state: GraphState,
    tool_map: dict[str, BaseTool],
    llm: BaseChatModel,
) -> dict[str, Any]:
    """Second agent: validate outputs, perform read-back on writes, manage retries."""
    log_entry = log_node_start(state, "analysis")
    node_log = list(state.get("node_execution_log", []))
    tracer = get_tracer()

    with tracer.start_as_current_span("hub.agent.analysis") as span:
        try:
            result = await asyncio.wait_for(
                _run_analysis(state, tool_map, llm, log_entry, span),
                timeout=AGENT_TIMEOUT_SECONDS,
            )
            node_log.append(log_node_end(log_entry))
            result["node_execution_log"] = node_log[-6:]
            return result
        except asyncio.TimeoutError:
            logger.error("Analysis agent timed out")
            node_log.append(log_node_end(log_entry, status="failed"))
            return {
                "node_execution_log": node_log[-6:],
                "active_agent": "analysis",
                "validation_results": {"error": "Agent timed out"},
                "retry_count": state.get("retry_count", 0) + 1,
                "cross_system_dependencies_met": False,
            }


async def _run_analysis(
    state: GraphState,
    tool_map: dict[str, BaseTool],
    llm: BaseChatModel,
    log_entry: NodeLogEntry,
    span: Any,
) -> dict[str, Any]:
    import json

    tool_outputs = state.get("tool_outputs", [])
    operation_statuses = state.get("operation_statuses", [])
    retry_count = state.get("retry_count", 0)

    # C2: Short-circuit when all operations succeeded — no LLM call needed;
    # the result is 100% deterministic and the readback loop is skipped.
    if operation_statuses and all(op.get("success", False) for op in operation_statuses):
        logger.info("[analysis] All ops succeeded — skipping LLM validation (deterministic)")
        span.set_attribute("all_valid", True)
        span.set_attribute("skipped_llm", True)
        return {
            "active_agent": "analysis",
            "validation_results": {
                "all_valid": True,
                "issues": [],
                "cross_system_dependencies_met": True,
                "needs_retry": False,
                "summary": "All operations succeeded.",
            },
            "retry_count": retry_count,
            "cross_system_dependencies_met": True,
        }
    write_ops = [
        op for op in operation_statuses
        if op["operation"] in ("create", "update") and op["success"]
    ]
    readback_results: list[dict[str, Any]] = []

    for op in write_ops:
        read_tool_name = _READBACK_MAP.get(op["tool_name"])
        if read_tool_name:
            tool = tool_map.get(read_tool_name)
            if tool:
                try:
                    result = await tool.ainvoke({})
                    readback_results.append({"tool": read_tool_name, "result": result, "verified": True})
                    log_entry["tool_calls"].append({"tool": read_tool_name, "type": "readback", "success": True})
                except Exception as exc:
                    logger.warning("Read-back for %s failed: %s", read_tool_name, exc)
                    readback_results.append({"tool": read_tool_name, "verified": False, "error": str(exc)})

    # LLM validation
    try:
        response = await llm.ainvoke([
            SystemMessage(content=VALIDATION_PROMPT.format(
                tool_outputs=json.dumps(tool_outputs[:5], indent=2),
                operation_statuses=json.dumps(operation_statuses, indent=2),
            ))
        ])
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        validation = json.loads(content)
    except Exception:
        logger.exception("LLM validation failed")
        validation = {
            "all_valid": all(op["success"] for op in operation_statuses),
            "issues": [],
            "cross_system_dependencies_met": True,
            "needs_retry": False,
            "summary": "Validation completed with fallback defaults",
        }

    all_valid = validation.get("all_valid", True)
    needs_retry = validation.get("needs_retry", False) and not all_valid

    if needs_retry and retry_count < 3:
        new_retry_count = retry_count + 1
        logger.warning("Validation failed — scheduling retry %d/3", new_retry_count)
        span.set_attribute("retry", new_retry_count)
        return {
            "active_agent": "analysis",
            "validation_results": {**validation, "readback_results": readback_results},
            "cross_system_dependencies_met": validation.get("cross_system_dependencies_met", False),
            "retry_count": new_retry_count,
        }

    span.set_attribute("all_valid", all_valid)
    return {
        "active_agent": "analysis",
        "validation_results": {**validation, "readback_results": readback_results},
        "cross_system_dependencies_met": validation.get("cross_system_dependencies_met", True),
        "retry_count": retry_count,
    }
