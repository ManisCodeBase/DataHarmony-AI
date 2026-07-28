"""OpenAPI drift check — T602.

Ensures all Feature 004 endpoint signatures remain unchanged when new
Feature 006 endpoints are added.

Strategy:
  1. Load the golden API spec from tests/contract/api_004_golden.json
  2. Introspect the current router modules to extract route definitions
  3. Verify every 004 endpoint still exists with the same method + path
  4. Verify new 006 endpoints exist and are additive (do not replace 004 ones)

This test does NOT require a running server or database — it reads the
Python source code / FastAPI router registrations directly.

Acceptance: All 004 endpoints unchanged in signature; test fails if any
legacy endpoint is removed or its path/method changes.
"""

import json
import pathlib
import importlib

import pytest

# Load golden file
_GOLDEN_PATH = pathlib.Path(__file__).parent / "api_004_golden.json"


def _load_golden() -> dict:
    with _GOLDEN_PATH.open() as f:
        return json.load(f)


def _get_all_routes() -> list[dict]:
    """Extract route definitions from the FastAPI routers without starting the server."""
    routes: list[dict] = []

    router_modules = [
        "routers.chat",
        "routers.health",
        "routers.reports",
        "routers.events",
        "routers.traces",
        "routers.cleanup_router",
        "routers.conversations",
    ]

    for mod_name in router_modules:
        try:
            mod = importlib.import_module(mod_name)
        except (ImportError, Exception):
            continue

        router = getattr(mod, "router", None)
        if router is None:
            continue

        for route in getattr(router, "routes", []):
            path = getattr(route, "path", "")
            methods = getattr(route, "methods", set()) or set()
            for method in methods:
                routes.append({"method": method.upper(), "path": f"/api{path}"})

    return routes


# ── 004 golden endpoint tests ─────────────────────────────────────────────────

def test_golden_file_exists():
    assert _GOLDEN_PATH.exists(), f"Golden API spec not found: {_GOLDEN_PATH}"


def test_golden_file_is_valid_json():
    golden = _load_golden()
    assert "endpoints" in golden
    assert len(golden["endpoints"]) >= 8, "Golden file should have ≥8 feature 004 endpoints"


@pytest.mark.parametrize("endpoint", _load_golden()["endpoints"])
def test_004_endpoint_still_registered(endpoint):
    """Every Feature 004 endpoint must still be registered in the current routers."""
    routes = _get_all_routes()
    method = endpoint["method"]
    path = endpoint["path"]

    # Normalize path for parametric routes (e.g. /api/reports/{id}/download)
    # Check if any route matches after normalizing path params
    def _normalize(p: str) -> str:
        import re
        return re.sub(r"\{[^}]+\}", "{param}", p)

    target_normalized = _normalize(path)
    matching = [
        r for r in routes
        if r["method"] == method and _normalize(r["path"]) == target_normalized
    ]

    available = [f"{r['method']} {r['path']}" for r in routes]
    assert matching, (
        f"Feature 004 endpoint {method} {path} is MISSING from current routers. "
        f"This is a BREAKING CHANGE. Available routes: {available}"
    )


def test_no_004_endpoint_removed():
    """Bulk check: all 004 paths are present (smoke test for accidental removal)."""
    golden = _load_golden()
    routes = _get_all_routes()
    route_signatures = {f"{r['method']}:{r['path']}" for r in routes}

    import re
    def _normalize(p: str) -> str:
        return re.sub(r"\{[^}]+\}", "{param}", p)

    normalized_routes = {
        f"{r['method']}:{_normalize(r['path'])}" for r in routes
    }

    missing = []
    for ep in golden["endpoints"]:
        sig = f"{ep['method']}:{_normalize(ep['path'])}"
        if sig not in normalized_routes:
            missing.append(sig)

    assert not missing, (
        f"The following Feature 004 endpoints have been REMOVED (breaking change): {missing}"
    )


# ── 006 additive endpoints ────────────────────────────────────────────────────

@pytest.mark.parametrize("endpoint", _load_golden()["new_006_endpoints"])
def test_006_endpoint_registered(endpoint):
    """All Feature 006 endpoints must be registered (additive)."""
    routes = _get_all_routes()

    import re
    def _normalize(p: str) -> str:
        return re.sub(r"\{[^}]+\}", "{param}", p)

    target = f"{endpoint['method']}:{_normalize(endpoint['path'])}"
    normalized = {f"{r['method']}:{_normalize(r['path'])}" for r in routes}

    assert target in normalized, (
        f"Feature 006 endpoint {endpoint['method']} {endpoint['path']} "
        f"not found in routers (available_from: {endpoint.get('available_from')})"
    )


# ── ChatRequest backward-compat ───────────────────────────────────────────────

def test_chat_request_still_accepts_message():
    """ChatRequest.message must remain a required field (backward compat)."""
    from schemas import ChatRequest
    req = ChatRequest(message="Hello")
    assert req.message == "Hello"


def test_chat_request_thread_id_is_optional():
    """thread_id is a NEW optional field — must not be required (backward compat)."""
    from schemas import ChatRequest

    # Must not raise even without thread_id
    req = ChatRequest(message="Hello")
    assert req.thread_id is None


def test_health_response_backward_compat():
    """HealthResponse legacy fields must all still be present."""
    from schemas import HealthResponse

    # Feature 004 callers only expected status, mcp_servers, total_tools_*
    # Use dict input (Pydantic v2 coerces to MCPServerStatus)
    resp = HealthResponse(
        status="ok",
        mcp_servers={"local": {"connected": True, "tools": 5}},
        total_tools_available=5,
        total_tools_expected=5,
    )
    assert resp.status == "ok"
    assert "local" in resp.mcp_servers
    assert resp.total_tools_available == 5
    # checkpointer is optional — legacy clients won't break if it's absent
    assert resp.checkpointer is None


def test_health_response_checkpointer_is_optional_field():
    """checkpointer must be an optional additive field, not required."""
    from schemas import HealthResponse, CheckpointerStatus

    # With checkpointer (v6 mode)
    resp_v6 = HealthResponse(
        status="ok",
        mcp_servers={},
        total_tools_available=0,
        total_tools_expected=0,
        checkpointer=CheckpointerStatus(connected=True),
    )
    assert resp_v6.checkpointer.connected is True

    # Without checkpointer (legacy mode) — must not fail
    resp_legacy = HealthResponse(
        status="ok",
        mcp_servers={},
        total_tools_available=0,
        total_tools_expected=0,
    )
    assert resp_legacy.checkpointer is None
