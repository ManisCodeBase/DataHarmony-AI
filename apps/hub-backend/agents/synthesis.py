"""Cross-system synthesis node.

Runs AFTER data_gathering / plan-execute and BEFORE report_compiler.
Produces SynthesisFindings that are rendered as a "Cross-System Insights"
section in the PDF report.

Spec rules (FR-401 to FR-405):
  - Skip entirely when tool_outputs contain data from only one system.
  - 30-second timeout on the LLM call; return empty findings on failure.
  - Use `llm.with_structured_output(SynthesisFindings)` — no free-form JSON.
  - Emit `synthesis_findings` SSE event via `pending_sse_events`.

Task: T402 (Wave 4 — Cross-System Synthesis)
"""

import asyncio
import json
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage

from agents.synthesis_models import SynthesisFindings
from graph.constants import SYNTHESIS_TIMEOUT_S
from graph.state import GraphState

logger = logging.getLogger(__name__)

_SYNTHESIS_SYSTEM_PROMPT = """\
You are a cross-system data analyst for an enterprise AI hub.

You have been given data retrieved from multiple enterprise systems.
Your task is to find MEANINGFUL connections, patterns, anomalies, and risks that
span more than one system and would not be visible in any single-system report.

Focus on:
  - Correlations: the same entity (person, account, project) appearing in multiple systems
    with related or contradictory information.
  - Anomalies: values that are outside expected ranges or inconsistent with other data.
  - Risk flags: business risks that only become visible when combining data from ≥2 systems
    (e.g. "Sales rep assigned to $2M opportunity is currently on Workday leave").
  - Recommendations: concrete, actionable next steps for the user.

Rules:
  - Only report findings that are genuinely cross-system. Do NOT include single-system insights.
  - If you find no meaningful cross-system insights, return empty lists for all fields.
  - Keep all text fields concise. 'finding' and 'description' max 500 characters.
  - 'severity' must be 'low', 'medium', or 'high'.

Respond ONLY with a valid JSON object matching the SynthesisFindings schema. No preamble."""


def _group_outputs_by_system(
    tool_outputs: list[dict[str, Any]]
) -> dict[str, list[dict[str, Any]]]:
    """Group successful tool outputs by enterprise system name.

    Only includes outputs where success=True so the LLM only sees valid data.
    """
    grouped: dict[str, list] = defaultdict(list)
    for output in tool_outputs:
        if not output.get("success"):
            continue
        system = output.get("system", "unknown")
        if system in ("unknown", "hub"):
            continue
        grouped[system].append({
            "tool": output.get("tool"),
            "result": output.get("result"),
        })
    return dict(grouped)


def _build_synthesis_context(grouped: dict[str, list[dict[str, Any]]]) -> str:
    """Serialize grouped tool outputs into a compact JSON string for the LLM.

    Truncates large result sets to keep the prompt within context limits.
    """
    compact: dict[str, Any] = {}
    for system, outputs in grouped.items():
        compact[system] = []
        for out in outputs:
            result = out.get("result", {})
            # Truncate large lists to avoid hitting context limits
            if isinstance(result, dict):
                items = result.get("items", [])
                if isinstance(items, list) and len(items) > 10:
                    result = {**result, "items": items[:10], "_truncated": True}
            compact[system].append({"tool": out["tool"], "result": result})
    try:
        return json.dumps(compact, indent=2, default=str)[:8000]
    except (TypeError, ValueError):
        return str(compact)[:8000]


def make_synthesis_node(llm: BaseChatModel):
    """Factory: returns a synthesis_node callable for StateGraph.add_node."""
    structured_llm = llm.with_structured_output(SynthesisFindings)

    async def synthesis_node(state: GraphState) -> dict[str, Any]:
        ts = datetime.now(timezone.utc).isoformat()
        tool_outputs = state.get("tool_outputs", [])
        empty_findings = SynthesisFindings()

        # FR-403: Skip when fewer than 2 distinct systems were queried
        grouped = _group_outputs_by_system(tool_outputs)
        if len(grouped) < 2:
            logger.info(
                "[synthesis] Skipping — only %d system(s) in tool_outputs (need ≥2)",
                len(grouped),
            )
            return {
                "synthesis_findings": empty_findings.model_dump(),
                "pending_sse_events": [{
                    "type": "synthesis_findings",
                    "skipped": True,
                    "reason": "Single-system query",
                    "timestamp": ts,
                    **empty_findings.summary_counts,
                }],
            }

        context_str = _build_synthesis_context(grouped)
        logger.info(
            "[synthesis] Analysing data from %d systems: %s",
            len(grouped),
            list(grouped.keys()),
        )

        try:
            findings: SynthesisFindings = await asyncio.wait_for(
                structured_llm.ainvoke(
                    [
                        SystemMessage(
                            content=f"{_SYNTHESIS_SYSTEM_PROMPT}\n\n"
                                    f"## Data by System\n\n{context_str}"
                        )
                    ]
                ),
                timeout=SYNTHESIS_TIMEOUT_S,
            )
        except asyncio.TimeoutError:
            logger.warning(
                "[synthesis] LLM call timed out after %ds — returning empty findings",
                SYNTHESIS_TIMEOUT_S,
            )
            findings = empty_findings
        except Exception as exc:  # noqa: BLE001
            logger.warning("[synthesis] LLM call failed (%s) — returning empty findings", exc)
            findings = empty_findings

        if not findings.is_empty:
            logger.info(
                "[synthesis] Found: %d correlations, %d anomalies, %d risk flags, %d recommendations",
                len(findings.correlations),
                len(findings.anomalies),
                len(findings.risk_flags),
                len(findings.recommendations),
            )

        return {
            "synthesis_findings": findings.model_dump(),
            "pending_sse_events": [{
                "type": "synthesis_findings",
                "skipped": False,
                "timestamp": ts,
                **findings.summary_counts,
            }],
        }

    return synthesis_node
