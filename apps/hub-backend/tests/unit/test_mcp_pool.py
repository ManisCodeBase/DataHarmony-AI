"""Unit tests for MCP client pool health types."""

import pytest
from mcp_clients.types import PoolHealth, ServerHealth


def test_pool_health_status_ok():
    health = PoolHealth(
        servers={
            name: ServerHealth(connected=True, tools=5)
            for name in ["local", "salesforce", "sap", "workday", "jira"]
        }
    )
    assert health.status == "ok"


def test_pool_health_status_degraded():
    health = PoolHealth(
        servers={
            "local": ServerHealth(connected=True, tools=5),
            "salesforce": ServerHealth(connected=False, error="timeout"),
        }
    )
    assert health.status == "degraded"


def test_pool_health_status_down():
    health = PoolHealth(servers={})
    assert health.status == "down"


def test_pool_health_all_disconnected():
    health = PoolHealth(
        servers={
            "local": ServerHealth(connected=False),
            "salesforce": ServerHealth(connected=False),
        }
    )
    assert health.status == "down"


def test_server_health_defaults():
    h = ServerHealth(connected=True)
    assert h.tools == 0
    assert h.error is None


def test_server_health_with_error():
    h = ServerHealth(connected=False, error="connection refused")
    assert not h.connected
    assert h.error == "connection refused"
