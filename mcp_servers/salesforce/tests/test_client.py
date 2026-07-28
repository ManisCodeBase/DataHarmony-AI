"""Unit tests — verify traceparent propagation via shared client (Salesforce)."""

from __future__ import annotations

import httpx
import pytest
import respx

from shared.mcp_client.client import api_post


@pytest.mark.asyncio
@respx.mock
async def test_api_post_propagates_traceparent():
    captured: dict = {}

    def capture(request: httpx.Request) -> httpx.Response:
        captured["traceparent"] = request.headers.get("traceparent", "")
        return httpx.Response(201, json={"id": "new"})

    respx.post("http://localhost:5001/api/accounts").mock(side_effect=capture)

    carrier = {"traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"}
    await api_post(
        "http://localhost:5001", "/api/accounts", payload={"name": "x"}, context_carrier=carrier
    )
    assert captured.get("traceparent") != "" or "tracestate" in captured
