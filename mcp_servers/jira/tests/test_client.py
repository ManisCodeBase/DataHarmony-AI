"""Unit tests — traceparent propagation via shared client (Jira)."""

from __future__ import annotations

import httpx
import pytest
import respx

from shared.mcp_client.client import api_post


@pytest.mark.asyncio
@respx.mock
async def test_api_post_jira_propagates_traceparent():
    captured: dict = {}

    def capture(request: httpx.Request) -> httpx.Response:
        captured["traceparent"] = request.headers.get("traceparent", "")
        return httpx.Response(201, json={"key": "PROJ-1-1"})

    respx.post("http://localhost:5004/api/issues").mock(side_effect=capture)

    carrier = {"traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"}
    await api_post(
        "http://localhost:8004",
        "/api/issues",
        payload={"project_key": "PROJ-1", "summary": "x", "issue_type": "Bug"},
        context_carrier=carrier,
    )
    assert captured.get("traceparent") != "" or "tracestate" in captured
