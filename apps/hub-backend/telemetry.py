"""OpenTelemetry setup for the Hub backend."""

import logging
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource
from settings import settings

logger = logging.getLogger(__name__)

_tracer_provider: TracerProvider | None = None


def setup_telemetry() -> None:
    """Configure OpenTelemetry tracing. Exports to Azure Monitor if configured."""
    global _tracer_provider

    resource = Resource.create({"service.name": "hub-backend"})
    provider = TracerProvider(resource=resource)

    if settings.applicationinsights_connection_string:
        try:
            from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
            exporter = AzureMonitorTraceExporter(
                connection_string=settings.applicationinsights_connection_string
            )
            provider.add_span_processor(BatchSpanProcessor(exporter))
            logger.info("Azure Monitor trace exporter configured")
        except ImportError:
            logger.warning("azure-monitor-opentelemetry-exporter not installed; falling back to console")
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    elif settings.app_env == "development":
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)
    _tracer_provider = provider
    logger.info("OpenTelemetry initialized for hub-backend")


def get_tracer(name: str = "hub-backend") -> trace.Tracer:
    """Return a named tracer."""
    return trace.get_tracer(name)


def get_current_trace_id() -> str:
    """Return the current trace ID as a hex string, or empty string if no span."""
    span = trace.get_current_span()
    ctx = span.get_span_context()
    if ctx and ctx.is_valid:
        return format(ctx.trace_id, "032x")
    return ""


def inject_trace_context() -> dict[str, str]:
    """Build a traceparent dict for propagation in MCP _meta fields."""
    span = trace.get_current_span()
    ctx = span.get_span_context()
    if ctx and ctx.is_valid:
        trace_id = format(ctx.trace_id, "032x")
        span_id = format(ctx.span_id, "016x")
        flags = "01" if ctx.trace_flags else "00"
        return {"traceparent": f"00-{trace_id}-{span_id}-{flags}"}
    return {}
