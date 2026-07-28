"""Unit tests for GraphState and helper functions."""

import pytest
from graph.state import (
    GraphState,
    create_initial_state,
    log_node_start,
    log_node_end,
    MAX_RETRY_COUNT,
)


def test_create_initial_state():
    state = create_initial_state("Show me accounts", "abc123")
    assert state["intent"] == "unknown"
    assert state["retry_count"] == 0
    assert state["trace_id"] == "abc123"
    assert len(state["messages"]) == 1
    assert state["messages"][0].content == "Show me accounts"


def test_log_node_start():
    state = create_initial_state("test", "trace1")
    entry = log_node_start(state, "data_gathering")
    assert entry["node"] == "data_gathering"
    assert entry["status"] == "running"
    assert entry["ended_at"] is None


def test_log_node_end():
    state = create_initial_state("test", "trace1")
    entry = log_node_start(state, "analysis")
    completed = log_node_end(entry)
    assert completed["status"] == "completed"
    assert completed["ended_at"] is not None
    assert completed["duration_ms"] is not None
    assert completed["duration_ms"] >= 0


def test_log_node_end_failed():
    state = create_initial_state("test", "trace1")
    entry = log_node_start(state, "data_gathering")
    failed = log_node_end(entry, status="failed")
    assert failed["status"] == "failed"


def test_max_retry_count():
    assert MAX_RETRY_COUNT == 3
