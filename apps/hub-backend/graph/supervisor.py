"""Supervisor construction for Wave 5 multi-agent topology.

Builds the canonical supervisor using `langgraph-supervisor.create_supervisor`.
Falls back to the hand-rolled supervisor (`graph/supervisor_fallback.py`) when:
  - `langgraph-supervisor` is not installed, OR
  - `HUB_SUPERVISOR=fallback` environment variable is set

The supervisor is wired as the `data_gathering` node in the main graph when
`HUB_MODE=v6`, replacing the plan-execute subgraph used in v6_synthesis.

Post-processing: Because `create_react_agent` workers accumulate tool results
in the `messages` state field (ToolMessage objects), a `_extract_tool_outputs`
step converts them to `tool_outputs` / `operation_statuses` for synthesis.

Spec ref: US-006-05, FR-502
Task: T504 (Wave 5)
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage

from graph.constants import MAX_HANDOFFS_PER_TURN
from graph.handoff_models import HandoffRecord
from graph.state import GraphState, OperationStatus
from graph.tool_registry import get_operation

logger = logging.getLogger(__name__)

_SUPERVISOR_PROMPT_PATH = Path(__file__).parent.parent / "agents" / "supervisor.md"


def _load_supervisor_prompt() -> str:
    try:
        return _SUPERVISOR_PROMPT_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "You are an enterprise AI supervisor. Dispatch sub-questions to specialized workers."


def _extract_tool_outputs_from_messages(
    messages: list,
) -> tuple[list[dict[str, Any]], list[OperationStatus]]:
    """Parse ToolMessage objects from the supervisor's message history into
    the `tool_outputs` / `operation_statuses` format expected by synthesis
    and report_compiler.

    Called once after the supervisor subgraph completes.
    """
    tool_outputs: list[dict[str, Any]] = []
    operation_statuses: list[OperationStatus] = []

    for msg in messages:
        if not isinstance(msg, ToolMessage):
            continue
        tool_name = getattr(msg, "name", "") or ""
        if not tool_name:
            continue
        system = tool_name.split("__")[0] if "__" in tool_name else "unknown"

        # Parse content
        content = getattr(msg, "content", "")
        result: dict[str, Any] = {}
        try:
            if isinstance(content, str):
                parsed = json.loads(content)
                if isinstance(parsed, dict):
                    result = parsed
                elif isinstance(parsed, list):
                    result = {"items": parsed}
                else:
                    result = {"value": parsed}
            elif isinstance(content, dict):
                result = content
            elif isinstance(content, list):
                # MCP content-block format: [{"type":"text","text":"..."}]
                if content and isinstance(content[0], dict) and "text" in content[0]:
                    inner = json.loads(content[0]["text"])
                    result = inner if isinstance(inner, dict) else {"items": inner}
                else:
                    result = {"items": content}
        except (json.JSONDecodeError, IndexError, TypeError):
            result = {"raw": str(content)[:500]}

        success = not result.get("error")
        try:
            op_kind = get_operation(tool_name)
        except ValueError:
            op_kind = "read"

        tool_outputs.append({
            "tool":       tool_name,
            "system":     system,
            "args":       {},
            "result":     result,
            "success":    success,
            "duration_ms": 0,
        })
        operation_statuses.append(OperationStatus(
            system=system,
            tool_name=tool_name,
            operation=op_kind,
            success=success,
            error_message=result.get("error") if not success else None,
        ))

    return tool_outputs, operation_statuses


def build_supervisor_graph(
    llm: BaseChatModel,
    workers: dict[str, Any],
    checkpointer: Optional[Any] = None,
) -> Any:
    """Build the supervisor+workers topology.

    Selects between canonical (`create_supervisor`) and fallback (hand-rolled)
    based on the `HUB_SUPERVISOR` env var and package availability.
    """
    use_fallback = os.getenv("HUB_SUPERVISOR", "canonical") == "fallback"

    if not use_fallback:
        try:
            return _build_canonical_supervisor(llm, workers, checkpointer)
        except ImportError:
            logger.warning(
                "langgraph-supervisor not installed — using fallback hand-rolled supervisor"
            )

    from graph.supervisor_fallback import build_fallback_supervisor
    return build_fallback_supervisor(llm, workers, checkpointer)


def _build_canonical_supervisor(
    llm: BaseChatModel,
    workers: dict[str, Any],
    checkpointer: Optional[Any] = None,
) -> Any:
    """Build supervisor using langgraph-supervisor.create_supervisor.

    Returns a compiled graph that can be wired as a node in the main graph.
    Uses post-processing to convert ToolMessages to tool_outputs format.
    """
    from langgraph_supervisor import create_supervisor

    prompt = _load_supervisor_prompt()
    worker_list = list(workers.values())

    supervisor = create_supervisor(
        agents=worker_list,
        model=llm,
        prompt=prompt,
        output_mode="last_message",
        add_handoff_back_messages=True,
    )

    compile_kwargs: dict[str, Any] = {"name": "supervisor"}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    compiled = supervisor.compile(**compile_kwargs)
    logger.info("Canonical supervisor compiled with %d workers", len(worker_list))
    return compiled


def make_tool_output_extractor_node():
    """Returns a node that converts supervisor's ToolMessages into tool_outputs.

    This post-processing node runs after the supervisor subgraph and before
    the synthesis node so that synthesis has properly formatted tool_outputs
    to group by system.
    """
    def extractor_node(state: GraphState) -> dict[str, Any]:
        messages = state.get("messages", [])
        existing_outputs = state.get("tool_outputs", [])

        # Only extract if tool_outputs is empty (canonical supervisor path)
        # If workers already populated tool_outputs (fallback path), skip.
        if existing_outputs:
            return {"pending_sse_events": []}

        new_outputs, new_statuses = _extract_tool_outputs_from_messages(messages)
        if new_outputs:
            logger.info(
                "[extractor] Extracted %d tool outputs from supervisor messages",
                len(new_outputs),
            )
        return {
            "tool_outputs":       new_outputs,
            "operation_statuses": new_statuses,
            "pending_sse_events": [],
        }

    return extractor_node
