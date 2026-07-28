"""Trace header injection for outgoing HTTP requests."""

from opentelemetry import trace
from opentelemetry.propagate import inject


def get_trace_headers() -> dict:
    """
    Get trace headers for propagation to downstream services.
    
    Returns:
        Dictionary with traceparent and tracestate headers
    """
    headers: dict = {}
    inject(headers)
    return headers
