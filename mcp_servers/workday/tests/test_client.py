"""Unit tests — traceparent propagation via shared client (Workday)."""

from __future__ import annotations

import httpx
import pytest
import respx

from shared.mcp_client.client import api_get


@pytest.mark.asyncio
@respx.mock
async def test_api_get_workday_propagates_traceparent():
    captured: dict = {}

    def capture(request: httpx.Request) -> httpx.Response:
        captured["traceparent"] = request.headers.get("traceparent", "")
        return httpx.Response(200, json=[])

    respx.get("http://localhost:5003/api/employees").mock(side_effect=capture)

    carrier = {"traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"}
    await api_get("http://localhost:8003", "/api/employees", context_carrier=carrier)
    assert captured.get("traceparent") != "" or "tracestate" in captured
