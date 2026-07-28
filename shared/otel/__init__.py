"""OpenTelemetry shared configuration module."""

from .setup import init_telemetry
from .headers import get_trace_headers

__all__ = ["init_telemetry", "get_trace_headers"]
