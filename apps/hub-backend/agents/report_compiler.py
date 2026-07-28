"""Report Compiler Agent — generates Markdown report from validated data."""

import asyncio
import logging
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage

from graph.state import GraphState, log_node_start, log_node_end
from telemetry import get_tracer

logger = logging.getLogger(__name__)
AGENT_TIMEOUT_SECONDS = 60.0

REPORT_NARRATIVE_PROMPT = """You are an enterprise report writer.

Intent: {intent}
Tool outputs summary:
{tool_summary}

Operation results:
{op_summary}

Write a clear, professional narrative for a business report. Include:
1. A 2-3 sentence executive summary
2. Key findings for each system's data
3. Any notable warnings or partial data situations

Format as structured Markdown with proper headings. Be concise but thorough."""


async def report_compiler_agent(
    state: GraphState,
    llm: BaseChatModel,
    pdf_generator: Any,
) -> dict[str, Any]:
    """Third agent: generates Markdown report and triggers PDF generation."""
    log_entry = log_node_start(state, "report_compiler")
    node_log = list(state.get("node_execution_log", []))
    tracer = get_tracer()

    with tracer.start_as_current_span("hub.agent.report_compiler") as span:
        try:
            result = await asyncio.wait_for(
                _run_report_compiler(state, llm, pdf_generator, log_entry, span),
                timeout=AGENT_TIMEOUT_SECONDS,
            )
            node_log.append(log_node_end(log_entry))
            result["node_execution_log"] = node_log[-6:]
            return result
        except asyncio.TimeoutError:
            logger.error("Report compiler agent timed out")
            node_log.append(log_node_end(log_entry, status="failed"))
            return {
                "node_execution_log": node_log[-6:],
                "active_agent": "report_compiler",
                "markdown_report": "# Report Generation Failed\n\nAgent timed out.",
                "pdf_bytes": None,
                "report_metadata": None,
            }


async def _run_report_compiler(
    state: GraphState,
    llm: BaseChatModel,
    pdf_generator: Any,
    log_entry: Any,
    span: Any,
) -> dict[str, Any]:
    """Core report compilation logic."""
    import json
    from datetime import datetime, timezone

    tool_outputs = state.get("tool_outputs", [])
    operation_statuses = state.get("operation_statuses", [])
    intent = state.get("intent", "read_report")
    trace_id = state.get("trace_id", "")
    validation_results = state.get("validation_results", {})
    synthesis_findings = state.get("synthesis_findings")  # Wave 4 — may be None or dict

    # Build summary strings for LLM
    def _result_keys(result: Any) -> list[str]:
        if isinstance(result, dict):
            return list(result.keys())
        if isinstance(result, list) and result and isinstance(result[0], dict):
            return list(result[0].keys())
        return ["raw_text"]

    tool_summary = json.dumps(
        [{"tool": t["tool"], "success": t.get("success"), "result_keys": _result_keys(t.get("result", {}))}
         for t in tool_outputs[:10]],
        indent=2,
    )
    op_summary = json.dumps(
        [{"system": op["system"], "operation": op["operation"], "success": op["success"],
          "error": op.get("error_message")}
         for op in operation_statuses],
        indent=2,
    )

    # LLM generates narrative
    try:
        response = await llm.ainvoke([
            SystemMessage(content=REPORT_NARRATIVE_PROMPT.format(
                intent=intent,
                tool_summary=tool_summary,
                op_summary=op_summary,
            ))
        ])
        narrative = response.content if hasattr(response, "content") else "Report data gathered."
    except Exception as exc:
        logger.error("LLM narrative generation failed: %s", exc)
        narrative = f"Data gathered from {len(tool_outputs)} tool calls."

    # Build systems list
    systems = list({op["system"] for op in operation_statuses})
    warnings = [
        op["error_message"] for op in operation_statuses
        if not op["success"] and op.get("error_message")
    ]

    # Generate Markdown via template
    from report.markdown_builder import MarkdownBuilder
    builder = MarkdownBuilder()
    markdown_report = builder.build(
        intent=intent,
        narrative=narrative,
        tool_outputs=tool_outputs,
        operation_statuses=operation_statuses,
        systems=systems,
        warnings=warnings,
        trace_id=trace_id,
        synthesis_findings=synthesis_findings,
    )

    # Generate PDF
    pdf_bytes: bytes | None = None
    filename: str | None = None
    try:
        pdf_bytes, filename = await pdf_generator.generate(
            markdown_content=markdown_report,
            intent=intent,
            trace_id=trace_id,
            metadata={"systems": systems, "tool_count": len(tool_outputs)},
        )
        span.set_attribute("pdf.filename", filename)
        span.set_attribute("pdf.size_bytes", len(pdf_bytes))
    except Exception as exc:
        logger.error("PDF generation failed: %s", exc)

    messages_to_add = [AIMessage(content=narrative[:500])]

    report_metadata = {
        "system_sources": systems,
        "tool_count": len(tool_outputs),
        "partial_results": len(warnings) > 0,
        "warning_messages": warnings,
        "filename": filename,
    }

    return {
        "active_agent": "report_compiler",
        "markdown_report": markdown_report,
        "pdf_bytes": pdf_bytes,
        "report_metadata": report_metadata,
        "messages": messages_to_add,
    }
