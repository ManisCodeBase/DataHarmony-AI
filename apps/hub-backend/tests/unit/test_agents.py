"""Unit tests for graph agents and routing logic."""

import pytest
from graph.router import route_after_ingest, route_after_analysis
from graph.state import create_initial_state


def _make_state(**overrides):
    state = create_initial_state("test message", "trace123")
    state.update(overrides)
    return state


def test_route_after_ingest_read():
    state = _make_state(intent="read_report")
    assert route_after_ingest(state) == "data_gathering"


def test_route_after_ingest_write():
    state = _make_state(intent="write_update")
    assert route_after_ingest(state) == "data_gathering"


def test_route_after_ingest_mixed():
    state = _make_state(intent="mixed")
    assert route_after_ingest(state) == "data_gathering"


def test_route_after_ingest_clarification():
    state = _make_state(intent="clarification_needed")
    assert route_after_ingest(state) == "clarification"


def test_route_after_analysis_success():
    state = _make_state(
        validation_results={"all_valid": True, "needs_retry": False},
        retry_count=0,
    )
    assert route_after_analysis(state) == "report_compiler"


def test_route_after_analysis_retry():
    state = _make_state(
        validation_results={"all_valid": False, "needs_retry": True},
        retry_count=1,
    )
    assert route_after_analysis(state) == "data_gathering"


def test_route_after_analysis_max_retries():
    state = _make_state(
        validation_results={"all_valid": False, "needs_retry": True},
        retry_count=3,
    )
    assert route_after_analysis(state) == "error_summary"


@pytest.mark.asyncio
async def test_classify_intent_read(mock_llm):
    from graph.classifier import classify_intent
    result = await classify_intent("Show me top 5 accounts", mock_llm)
    assert result == "read_report"


@pytest.mark.asyncio
async def test_classify_intent_fallback_on_error():
    from graph.classifier import classify_intent
    from unittest.mock import MagicMock, AsyncMock

    llm = MagicMock()
    llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM error"))
    result = await classify_intent("something", llm)
    assert result == "clarification_needed"
