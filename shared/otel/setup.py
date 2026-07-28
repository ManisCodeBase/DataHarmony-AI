"""OpenTelemetry setup for Azure Monitor integration."""

import os
from opentelemetry import trace


def init_telemetry(service_name: str) -> trace.Tracer:
    """
    Initialize OpenTelemetry with Azure Monitor.
    
    Args:
        service_name: Name of the service for tracing
        
    Returns:
        Configured tracer instance
    """
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    
    if connection_string:
        try:
            from azure.monitor.opentelemetry import configure_azure_monitor
            configure_azure_monitor(
                connection_string=connection_string,
                service_name=service_name,
                enable_live_metrics=True,
            )
        except ImportError:
            pass
    
    return trace.get_tracer(service_name)
