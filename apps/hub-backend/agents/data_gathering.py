"""Data Gathering Agent — calls MCP tools via native LangChain tool binding.

In HUB_MODE=v6_hitl+, every write tool call is gated through the
HITL approval gate (graph/approval_gate.py) before execution.
"""

import asyncio
import logging
import time
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from langchain_core.tools import BaseTool

from graph.state import GraphState, NodeLogEntry, OperationStatus, log_node_start, log_node_end
from graph.classifier import classify_intent
from graph.tool_registry import get_operation
from settings import settings
from telemetry import get_tracer

logger = logging.getLogger(__name__)
AGENT_TIMEOUT_SECONDS = 60.0

DATA_GATHERING_SYSTEM = """You are a data gathering agent for an enterprise AI hub.

Call the appropriate tools to fulfil the user's request based on the detected intent:
- read_report: use read/list/get tools to fetch data
- write_update: you MUST call the relevant create/update/delete tool — do NOT just describe the action in text
- mixed: combine read and write tools as needed

IMPORTANT for write_update: Always call the tool. Never explain without calling it.

Call all tools needed in a single response. If no tools are relevant, do not call any."""


async def data_gathering_agent(
    state: GraphState,
    tools: list[BaseTool],
    llm: BaseChatModel,
) -> dict[str, Any]:
    """First agent: classify intent, then use LLM tool-calling to execute MCP tools."""
    tracer = get_tracer()
    log_entry = log_node_start(state, "data_gathering")
    node_log = list(state.get("node_execution_log", []))

    with tracer.start_as_current_span("hub.agent.data_gathering") as span:
        try:
            result = await asyncio.wait_for(
                _run_data_gathering(state, tools, llm, log_entry, span),
                timeout=AGENT_TIMEOUT_SECONDS,
            )
            node_log.append(log_node_end(log_entry))
            result["node_execution_log"] = node_log[-6:]
            return result
        except asyncio.TimeoutError:
            logger.error("Data gathering agent timed out after %ds", AGENT_TIMEOUT_SECONDS)
            span.set_attribute("timeout", True)
            node_log.append(log_node_end(log_entry, status="failed"))
            return {
                "node_execution_log": node_log[-6:],
                "active_agent": "data_gathering",
                "operation_statuses": [
                    OperationStatus(
                        system="hub",
                        tool_name="data_gathering_agent",
                        operation="gather",
                        success=False,
                        error_message="Agent timed out after 60 seconds",
                    )
                ],
            }


async def _run_data_gathering(
    state: GraphState,
    tools: list[BaseTool],
    llm: BaseChatModel,
    log_entry: NodeLogEntry,
    span: Any,
) -> dict[str, Any]:
    last_message = state["messages"][-1].content if state["messages"] else ""

    # C1: Reuse intent classified by ingest_node — avoids a second LLM call for the same message.
    intent = state.get("intent") or await classify_intent(last_message, llm)
    span.set_attribute("intent", intent)

    if intent == "clarification_needed":
        return {
            "intent": intent,
            "active_agent": "data_gathering",
            "tool_outputs": [],
            "operation_statuses": [],
        }

    # Bind tools to the LLM — lets the model use the OpenAI/Anthropic function-calling
    # protocol rather than requiring us to parse ad-hoc JSON responses.
    # For write_update intent, require at least one tool call so the LLM cannot
    # bypass the HITL approval gate by responding in plain text.
    tool_choice = "required" if intent == "write_update" else "auto"
    model_with_tools = llm.bind_tools(tools, tool_choice=tool_choice)

    response: AIMessage = await model_with_tools.ainvoke([
        SystemMessage(content=DATA_GATHERING_SYSTEM + f"\n\nIntent: {intent}"),
        HumanMessage(content=last_message),
    ])
    span.set_attribute("tool_calls_requested", len(response.tool_calls))

    # Execute every tool call the LLM requested
    tool_map = {t.name: t for t in tools}
    tool_outputs: list[dict[str, Any]] = []
    operation_statuses: list[OperationStatus] = []
    extra_messages = []

    for tc in response.tool_calls:
        tool_name: str = tc["name"]
        tool_args: dict = tc.get("args", {})
        system = tool_name.split("__")[0] if "__" in tool_name else "unknown"
        tool = tool_map.get(tool_name)

        if tool is None:
            logger.warning("LLM requested unknown tool: %s", tool_name)
            continue

        # ── HITL approval gate (v6_hitl+) ───────────────────────────────
        # Gate is only invoked for write tools in v6_hitl+ mode.
        # interrupt() pauses graph execution; graph resumes when the user
        # POSTs to /api/chat/{thread_id}/resume with their decision.
        if settings.hub_mode_at_least("v6_hitl"):
            try:
                op_kind = get_operation(tool_name)
            except ValueError:
                op_kind = "read"  # unknown tools treated as reads (safe default)

            if op_kind == "write":
                from graph.approval_gate import gate_write_tool_call, apply_approval_decision
                thread_id = state.get("thread_id")
                decision = gate_write_tool_call(tool_name, tool_args, thread_id=thread_id)
                should_execute, tool_args = apply_approval_decision(decision, tool_args)

                if not should_execute:
                    operation_statuses.append(OperationStatus(
                        system=system,
                        tool_name=tool_name,
                        operation=op_kind,
                        success=False,
                        error_message=f"Write rejected by user: {decision.get('reason', 'rejected')}",
                    ))
                    log_entry["tool_calls"].append({"tool": tool_name, "success": False, "skipped": True})
                    continue
        # ─────────────────────────────────────────────────────────────

        start_ts = time.time()
        try:
            result = await tool.ainvoke(tool_args)
            duration_ms = round((time.time() - start_ts) * 1000, 2)
            tool_outputs.append({
                "tool": tool_name,
                "system": system,
                "args": tool_args,
                "result": result,
                "success": True,
                "duration_ms": duration_ms,
            })
            operation_statuses.append(OperationStatus(
                system=system,
                tool_name=tool_name,
                operation=_infer_operation(tool_name),
                success=True,
                error_message=None,
            ))
            log_entry["tool_calls"].append({"tool": tool_name, "success": True})
        except Exception:
            logger.exception("Tool %s failed", tool_name)
            error_msg = f"⚠️ {system} tool '{tool_name}' failed"
            operation_statuses.append(OperationStatus(
                system=system,
                tool_name=tool_name,
                operation=_infer_operation(tool_name),
                success=False,
                error_message=error_msg,
            ))
            extra_messages.append(AIMessage(content=error_msg))

    return {
        "intent": intent,
        "active_agent": "data_gathering",
        "tool_outputs": tool_outputs,
        "operation_statuses": operation_statuses,
        "messages": extra_messages,
    }


def _infer_operation(tool_name: str) -> str:
    """Legacy operation inference (kept for backward-compat with existing log entries).

    In v6_hitl+ mode, graph/tool_registry.py is the authoritative source.
    """
    lower = tool_name.lower()
    if any(k in lower for k in ("create", "add", "insert", "new")):
        return "create"
    if any(k in lower for k in ("update", "edit", "modify", "set")):
        return "update"
    if any(k in lower for k in ("delete", "remove")):
        return "delete"
    return "read"
