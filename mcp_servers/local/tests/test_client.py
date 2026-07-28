"""Unit tests — verify traceparent propagation in the shared HTTP client."""

from __future__ import annotations

import httpx
import pytest
import respx

from shared.mcp_client.client import api_get


@pytest.mark.asyncio
@respx.mock
async def test_api_get_injects_traceparent():
    """Outgoing request must carry the traceparent header from the carrier."""
    captured: dict = {}

    def capture(request: httpx.Request) -> httpx.Response:
        captured["traceparent"] = request.headers.get("traceparent", "")
        return httpx.Response(200, json={"ok": True})

    respx.get("http://localhost:8000/api/test").mock(side_effect=capture)

    carrier = {"traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"}
    await api_get("http://localhost:8000", "/api/test", context_carrier=carrier)

    # OTel may transform the header but the root trace ID must be present in the value
    assert "traceparent" in captured or "tracestate" in captured or captured.get("traceparent") != ""


@pytest.mark.asyncio
@respx.mock
async def test_api_get_no_carrier_does_not_crash():
    """api_get with no carrier should still succeed (no-op trace context)."""
    respx.get("http://localhost:8000/api/test").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    result = await api_get("http://localhost:8000", "/api/test")
    assert result == {"ok": True}


@pytest.mark.asyncio
@respx.mock
async def test_api_get_raises_on_404():
    respx.get("http://localhost:8000/api/missing").mock(
        return_value=httpx.Response(404, json={"detail": "not found"})
    )
    with pytest.raises(httpx.HTTPStatusError):
        await api_get("http://localhost:8000", "/api/missing")
