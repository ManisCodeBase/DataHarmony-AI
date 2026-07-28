"""
Async HTTP helpers for MCP server → FastAPI backend calls.

Each helper:
  1. Extracts an OTel context from ``context_carrier`` (W3C traceparent / tracestate).
  2. Attaches it as the current context so the outgoing span is a child of the Hub span.
  3. Injects ``traceparent`` / ``tracestate`` headers into the outgoing request.
  4. Enforces a 30-second timeout (NFR-003).
  5. Raises ``httpx.HTTPStatusError`` for non-2xx responses — callers convert to ``ToolError``.
"""

from __future__ import annotations

import httpx
from opentelemetry import context as otel_context
from opentelemetry.propagate import extract, inject


async def api_get(
    base_url: str,
    path: str,
    context_carrier: dict | None = None,
) -> dict:
    """GET ``base_url + path`` with W3C trace propagation from *context_carrier*."""
    ctx = extract(context_carrier or {})
    token = otel_context.attach(ctx)
    try:
        headers: dict[str, str] = {}
        inject(headers)
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{base_url}{path}", headers=headers)
            resp.raise_for_status()
            return resp.json()
    finally:
        otel_context.detach(token)


async def api_post(
    base_url: str,
    path: str,
    payload: dict,
    context_carrier: dict | None = None,
) -> dict:
    """POST JSON *payload* to ``base_url + path`` with trace propagation."""
    ctx = extract(context_carrier or {})
    token = otel_context.attach(ctx)
    try:
        headers: dict[str, str] = {}
        inject(headers)
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{base_url}{path}", json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    finally:
        otel_context.detach(token)


async def api_patch(
    base_url: str,
    path: str,
    payload: dict,
    context_carrier: dict | None = None,
) -> dict:
    """PATCH *payload* at ``base_url + path`` with trace propagation."""
    ctx = extract(context_carrier or {})
    token = otel_context.attach(ctx)
    try:
        headers: dict[str, str] = {}
        inject(headers)
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.patch(f"{base_url}{path}", json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    finally:
        otel_context.detach(token)
