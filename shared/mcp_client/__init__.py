"""Shared HTTP client module for MCP servers — OTel trace propagation included."""

from .client import api_get, api_post, api_patch

__all__ = ["api_get", "api_post", "api_patch"]
