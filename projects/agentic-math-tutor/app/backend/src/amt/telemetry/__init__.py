"""Local OpenTelemetry tracing and metrics (ADR-0009 item 6, Q-OTEL option a). Content-free by construction.

Only IDs, event types, rung numbers, durations, token counts and cost leave the code, through one allow-list.
Exporters: none (default), console (stderr) or file (under the gitignored backend/.otel). Nothing goes over the network.
"""

from amt.telemetry.core import (
    ALLOWED_ATTRIBUTES,
    SPAN_NAMES,
    Telemetry,
    capture_message_content_enabled,
    configure,
    filter_attributes,
    get_telemetry,
)

__all__ = [
    "ALLOWED_ATTRIBUTES",
    "SPAN_NAMES",
    "Telemetry",
    "capture_message_content_enabled",
    "configure",
    "filter_attributes",
    "get_telemetry",
]
