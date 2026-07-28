"""Integration tests for health endpoint."""

import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from mcp_clients.types import PoolHealth, ServerHealth


@pytest.fixture
def client():
    """Test client with mocked MCP pool."""
    mock_pool = MagicMock()
    mock_pool.get_health.return_value = PoolHealth(
        servers={
            "local": ServerHealth(connected=True, tools=5),
            "salesforce": ServerHealth(connected=True, tools=7),
            "sap": ServerHealth(connected=False, error="timeout"),
            "workday": ServerHealth(connected=True, tools=6),
            "jira": ServerHealth(connected=True, tools=7),
        },
        total_tools_available=25,
        total_tools_expected=32,
    )

    from fastapi import FastAPI
    from routers.health import router as health_router

    test_app = FastAPI()
    test_app.include_router(health_router, prefix="/api")
    test_app.state.mcp_pool = mock_pool

    return TestClient(test_app)


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "degraded", "down")
    assert "mcp_servers" in data
    assert "total_tools_available" in data


def test_health_degraded_mode(client):
    response = client.get("/api/health")
    data = response.json()
    assert data["status"] == "degraded"
    assert data["mcp_servers"]["sap"]["connected"] is False
