"""PDF generator using xhtml2pdf — converts Markdown to A4 PDF (no native deps)."""

import asyncio
import io
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import markdown as md_lib
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "templates"


class PDFGenerator:
    """Converts Markdown content to PDF via HTML using xhtml2pdf."""

    def __init__(
        self,
        template_dir: Path = TEMPLATES_DIR,
        output_dir: Path = Path("./reports"),
    ) -> None:
        self.template_dir = template_dir
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        # autoescape must be OFF here: the `content` variable is already
        # rendered HTML (from markdown → HTML conversion) and must not be
        # re-escaped into literal tag text.
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=False,
        )

    async def generate(
        self,
        markdown_content: str,
        intent: str,
        trace_id: str,
        metadata: dict[str, Any],
    ) -> tuple[bytes, str]:
        """Convert Markdown → HTML → PDF. Returns (pdf_bytes, filename)."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe_intent = intent.replace("_", "-")
        filename = f"report_{timestamp}_{safe_intent}.pdf"
        systems: list[str] = metadata.get("systems", [])

        pdf_bytes = await asyncio.get_event_loop().run_in_executor(
            None,
            self._generate_sync,
            markdown_content,
            intent,
            trace_id,
            filename,
            systems,
        )
        logger.info("Generated PDF: %s (%d bytes)", filename, len(pdf_bytes))
        return pdf_bytes, filename

    def _generate_sync(
        self,
        markdown_content: str,
        intent: str,
        trace_id: str,
        filename: str,
        systems: list[str] | None = None,
    ) -> bytes:
        """Synchronous PDF generation via xhtml2pdf (pure Python, no GTK needed)."""
        from xhtml2pdf import pisa

        # Convert Markdown → HTML body
        html_body = md_lib.markdown(
            markdown_content,
            extensions=["tables", "fenced_code", "nl2br"],
        )

        # Wrap in base template
        template = self.jinja_env.get_template("base_report.html")
        generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        full_html = template.render(
            title=self._report_title(intent, systems),
            generated_at=generated_at,
            intent=intent.replace("_", " ").title(),
            trace_id=trace_id,
            content=html_body,
        )

        buf = io.BytesIO()
        result = pisa.pisaDocument(io.StringIO(full_html), buf)
        if result.err:
            raise RuntimeError(f"xhtml2pdf error: {result.err}")
        return buf.getvalue()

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
