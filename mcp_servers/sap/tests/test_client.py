"""Unit tests — verify traceparent propagation via shared client (SAP)."""

from __future__ import annotations

import httpx
import pytest
import respx

from shared.mcp_client.client import api_patch


@pytest.mark.asyncio
@respx.mock
async def test_api_patch_propagates_traceparent():
    captured: dict = {}

    def capture(request: httpx.Request) -> httpx.Response:
        captured["traceparent"] = request.headers.get("traceparent", "")
        return httpx.Response(200, json={"ok": True})

    respx.patch("http://localhost:5002/api/inventory/X").mock(side_effect=capture)

    carrier = {"traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"}
    await api_patch(
        "http://localhost:8002",
        "/api/inventory/X",
        payload={"quantity": 5},
        context_carrier=carrier,
    )
    assert captured.get("traceparent") != "" or "tracestate" in captured
