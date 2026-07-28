"""Unit tests for PDF pipeline."""

import pytest
from pathlib import Path
from report.markdown_builder import MarkdownBuilder


def test_markdown_builder_read_report():
    builder = MarkdownBuilder()
    md = builder.build(
        intent="read_report",
        narrative="Here are the top accounts.",
        tool_outputs=[
            {
                "tool": "salesforce__list_accounts",
                "system": "salesforce",
                "result": {"items": [{"id": 1, "name": "Acme"}]},
                "success": True,
            }
        ],
        operation_statuses=[
            {"system": "salesforce", "tool_name": "salesforce__list_accounts",
             "operation": "read", "success": True, "error_message": None}
        ],
        systems=["salesforce"],
        warnings=[],
        trace_id="trace123",
    )
    assert "Enterprise Data Report" in md or "Read" in md
    assert "trace123" in md


def test_markdown_builder_with_warnings():
    builder = MarkdownBuilder()
    md = builder.build(
        intent="read_report",
        narrative="Partial data only.",
        tool_outputs=[],
        operation_statuses=[
            {"system": "sap", "tool_name": "sap__list_products",
             "operation": "read", "success": False, "error_message": "SAP unavailable"}
        ],
        systems=["sap"],
        warnings=["SAP unavailable"],
        trace_id="warn123",
    )
    assert "warn123" in md


def test_markdown_builder_list_to_table():
    builder = MarkdownBuilder()
    result = builder._list_to_table([{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}])
    assert "id" in result
    assert "Alice" in result


def test_fallback_report():
    builder = MarkdownBuilder()
    md = builder._fallback_report("mixed", "Some narrative", "trace999", ["Warning 1"])
    assert "trace999" in md
    assert "Warning 1" in md
