"""Builds Markdown report content from tool outputs using Jinja2 templates."""

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "templates"

TEMPLATE_MAP = {
    "read_report":  "read_report.md.j2",
    "write_update": "write_update.md.j2",
    "mixed":        "mixed.md.j2",
}


class MarkdownBuilder:
    """Renders Markdown report templates with gathered data."""

    def __init__(self, templates_dir: Path = TEMPLATES_DIR) -> None:
        self.env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            autoescape=select_autoescape(["html"]),
        )

    def build(
        self,
        intent: str,
        narrative: str,
        tool_outputs: list[dict[str, Any]],
        operation_statuses: list[dict[str, Any]],
        systems: list[str],
        warnings: list[str],
        trace_id: str,
        synthesis_findings: Optional[dict[str, Any]] = None,
    ) -> str:
        """Render the appropriate template and return Markdown string.

        Args:
            synthesis_findings: serialised SynthesisFindings dict (from state).
                If non-empty (has correlations / risk_flags / etc.), a
                'Cross-System Insights' section is included in the report.
        """
        template_name = TEMPLATE_MAP.get(intent, "read_report.md.j2")

        try:
            template = self.env.get_template(template_name)
        except Exception:
            logger.warning("Template %s not found, using fallback", template_name)
            return self._fallback_report(intent, narrative, trace_id, warnings)

        sections = self._build_sections(tool_outputs)
        operations = [
            {
                "system":    op["system"],
                "operation": op["operation"],
                "success":   op["success"],
                "details":   op.get("error_message") or "OK",
            }
            for op in operation_statuses
        ]

        # Determine whether to include synthesis section
        synthesis: Optional[dict[str, Any]] = None
        if synthesis_findings:
            from agents.synthesis_models import SynthesisFindings
            findings = SynthesisFindings.model_validate(synthesis_findings)
            if not findings.is_empty:
                synthesis = findings.model_dump()

        context = {
            "title":       self._report_title(intent, systems),
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "intent":      intent.replace("_", " ").title(),
            "systems":     systems or ["Unknown"],
            "summary":     narrative,
            "sections":    sections,
            "operations":  operations,
            "warnings":    warnings,
            "trace_id":    trace_id,
            "synthesis":   synthesis,   # None when no cross-system findings
        }

        return template.render(**context)

    def _build_sections(self, tool_outputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Group tool outputs into report sections."""
        sections: list[dict[str, Any]] = []
        for output in tool_outputs:
            if not output.get("success"):
                continue
            result = output.get("result", {})
            content = self._format_result(result)
            sections.append({
                "title": f"{output['system'].title()} — {output['tool']}",
                "content": content,
                "warning": None if output.get("success") else f"Failed: {output.get('error')}",
            })
        return sections

    def _format_result(self, result: Any) -> str:
        """Format tool result as Markdown.

        MCP tools via langchain-mcp-adapters return one of:
          - A plain string (often JSON-encoded)
          - A list of content blocks: [{"type": "text", "text": "..."}, ...]
        Both are unwrapped before further formatting.
        """
        import json

        # Unwrap MCP content-block format: [{"type": "text", "text": "..."}]
        if isinstance(result, list) and result and isinstance(result[0], dict) and "type" in result[0]:
            result = "\n".join(
                block.get("text", "") for block in result if block.get("type") == "text"
            )

        # Try to parse a JSON string into a native Python structure
        if isinstance(result, str):
            stripped = result.strip()
            if stripped.startswith(("{", "[")):
                try:
                    result = json.loads(stripped)
                except json.JSONDecodeError:
                    pass

        if isinstance(result, dict):
            items = result.get("items", result.get("data", result.get("content", [])))
            if isinstance(items, list) and items:
                return self._list_to_table(items)
            lines = [f"**{k}:** {v}" for k, v in result.items() if not isinstance(v, (dict, list))]
            return "\n".join(lines) or "_No data_"
        if isinstance(result, list) and result:
            return self._list_to_table(result)
        return str(result) if result else "_No data returned_"

    def _list_to_table(self, items: list[Any]) -> str:
        """Convert a list of dicts to a Markdown table."""
        if not items or not isinstance(items[0], dict):
            return "\n".join(f"- {item}" for item in items[:20])

        headers = list(items[0].keys())[:6]
        rows = [headers]
        rows.append(["---"] * len(headers))
        for item in items[:20]:
            rows.append([str(item.get(h, "")) for h in headers])

        return "\n".join("| " + " | ".join(row) + " |" for row in rows)

    def _report_title(self, intent: str, systems: list[str] | None = None) -> str:
        base = {
            "read_report": "Enterprise Data Report",
            "write_update": "Data Update Report",
            "mixed": "Mixed Operations Report",
        }.get(intent, "Enterprise Report")
        if systems:
            system_str = " · ".join(s.title() for s in sorted(set(systems)) if s not in ("hub", "unknown"))
            if system_str:
                return f"{base} — {system_str}"
        return base

    def _fallback_report(
        self, intent: str, narrative: str, trace_id: str, warnings: list[str]
    ) -> str:
        warning_md = "\n".join(f"- ⚠️ {w}" for w in warnings) if warnings else "_None_"
        return f"""# {self._report_title(intent)}

**Generated:** {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}  
**Trace ID:** `{trace_id}`

## Summary

{narrative}

## Warnings

{warning_md}
"""
