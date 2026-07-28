"""Test fixtures shared across Local MCP server tests."""

import pytest


class MockContext:
    """Minimal FastMCP Context stub for unit tests."""

    def __init__(self, meta: dict | None = None) -> None:
        self.meta = meta or {}


@pytest.fixture
def mock_ctx() -> MockContext:
    return MockContext()


@pytest.fixture
def traced_ctx() -> MockContext:
    return MockContext(meta={"traceparent": "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"})
