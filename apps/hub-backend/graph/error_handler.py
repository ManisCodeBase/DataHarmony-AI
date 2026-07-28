"""Error summary node — returns partial results when retries are exhausted."""

from typing import Any
from langchain_core.messages import AIMessage
from graph.state import GraphState, log_node_start, log_node_end


def generate_partial_result(state: GraphState) -> dict[str, Any]:
    """Generate a partial result report when validation retries are exhausted."""
    log_entry = log_node_start(state, "error_summary")
    node_log = list(state.get("node_execution_log", []))

    tool_outputs = state.get("tool_outputs", [])
    operation_statuses = state.get("operation_statuses", [])

    successful_outputs = [t for t in tool_outputs if t.get("success")]
    failed_ops = [
        op for op in operation_statuses if not op["success"]
    ]

    warning_lines = [
        f"- ⚠️ {op['system']}: {op.get('error_message', 'operation failed')}"
        for op in failed_ops
    ]

    markdown_report = f"""# Partial Results Report

> ⚠️ **Warning:** Maximum retries reached. The following data may be incomplete.

## Available Data

{len(successful_outputs)} of {len(tool_outputs)} tool calls succeeded.

## Warnings

{chr(10).join(warning_lines) if warning_lines else "No specific warnings."}

## Partial Data

Data from {len(successful_outputs)} successful tool calls is available below.
Please retry your request or contact support if issues persist.

*Trace ID: `{state.get("trace_id", "unknown")}`*
"""

    summary_message = (
        f"I was able to gather partial data ({len(successful_outputs)}/{len(tool_outputs)} operations succeeded). "
        f"The following systems had issues: "
        f"{', '.join(set(op['system'] for op in failed_ops)) or 'none'}. "
        "A partial report has been generated."
    )

    node_log.append(log_node_end(log_entry))

    return {
        "active_agent": "error_summary",
        "markdown_report": markdown_report,
        "messages": [AIMessage(content=summary_message)],
        "node_execution_log": node_log[-6:],
        "report_metadata": {
            "system_sources": list({op["system"] for op in operation_statuses}),
            "tool_count": len(tool_outputs),
            "partial_results": True,
            "warning_messages": [op.get("error_message", "") for op in failed_ops if op.get("error_message")],
        },
    }
