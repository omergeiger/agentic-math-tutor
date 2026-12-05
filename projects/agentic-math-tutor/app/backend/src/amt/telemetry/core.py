"""Telemetry core. Every attribute passes `filter_attributes`; span names are a fixed set; no events, no exception text."""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import sys
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any

from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    ConsoleMetricExporter,
    MetricReader,
    PeriodicExportingMetricReader,
)
from opentelemetry.sdk.metrics.view import View
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    ConsoleSpanExporter,
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)

GENAI_CAPTURE_VAR = "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"

# The only attributes that may be exported. Anything else is dropped (minors-privacy: IDs, types, timings, counts, cost).
ALLOWED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "amt.session",  # anonymous per-process pseudonym of the session id, never the id itself
        "amt.event",  # coded event type
        "amt.trigger",  # turn trigger: text or idle
        "amt.lang",
        "amt.rung_from",
        "amt.rung_to",
        "amt.tokens",
        "amt.cost_usd",
        "amt.duration_ms",
        "amt.error_type",  # exception class name or coded key, never its message
        "amt.prompt_version",
        "amt.curriculum_version",
        "amt.ladder_version",
    }
)
SPAN_NAMES: frozenset[str] = frozenset({"tutor.turn", "model.call", "ladder.transition", "error"})
_SAFE_STR = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")  # short code-like tokens only: free text never matches


def filter_attributes(attrs: Mapping[str, Any]) -> dict[str, str | int | float | bool]:
    """Keep allow-listed keys with a scalar value. Strings must look like a short code (no spaces, <= 64 chars)."""
    out: dict[str, str | int | float | bool] = {}
    for key, value in attrs.items():
        if key not in ALLOWED_ATTRIBUTES:
            continue
        if isinstance(value, bool | int | float):
            out[key] = value
        elif isinstance(value, str) and _SAFE_STR.match(value):
            out[key] = value
    return out


def capture_message_content_enabled() -> bool:
    return os.environ.get(GENAI_CAPTURE_VAR, "false").strip().lower() in {"1", "true", "yes", "on"}


class _FilteringExporter(SpanExporter):
    """Defence in depth: re-applies the allow-list to every finished span and drops events and links before export."""

    def __init__(self, inner: SpanExporter) -> None:
        self._inner = inner

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        clean = [
            ReadableSpan(
                name=s.name if s.name in SPAN_NAMES else "error",
                context=s.context,
                parent=s.parent,
                resource=s.resource,
                attributes=filter_attributes(dict(s.attributes or {})),
                kind=s.kind,
                status=s.status,
                start_time=s.start_time,
                end_time=s.end_time,
                instrumentation_scope=s.instrumentation_scope,
            )
            for s in spans
        ]
        return self._inner.export(clean)

    def shutdown(self) -> None:
        self._inner.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return self._inner.force_flush(timeout_millis)


class _SpanHandle:
    def __init__(self) -> None:
        self.attrs: dict[str, Any] = {}

    def set(self, **attrs: Any) -> None:
        self.attrs.update(attrs)


class Telemetry:
    """Facade used by the app. With exporter `none` and no injected exporter every call is a cheap no-op."""

    def __init__(
        self,
        exporter: str = "none",
        out_dir: Path | None = None,
        *,
        span_exporter: SpanExporter | None = None,
        metric_reader: MetricReader | None = None,
    ) -> None:
        os.environ[GENAI_CAPTURE_VAR] = (
            "false"  # locked off; nothing here ever records prompts or completions
        )
        self.exporter = exporter
        self._salt = secrets.token_bytes(16)  # per process: pseudonyms cannot be linked across runs
        self._files: list[IO[str]] = []
        self._tracer_provider: TracerProvider | None = None
        self._meter_provider: MeterProvider | None = None
        self.enabled = exporter != "none" or span_exporter is not None or metric_reader is not None
        if not self.enabled:
            return
        span_out, metric_out = self._streams(exporter, out_dir)
        if span_exporter is None and span_out is not None:
            span_exporter = ConsoleSpanExporter(
                out=span_out, formatter=lambda s: s.to_json(indent=None) + "\n"
            )
        if metric_reader is None and metric_out is not None:
            metric_reader = PeriodicExportingMetricReader(
                ConsoleMetricExporter(out=metric_out), export_interval_millis=60_000
            )
        resource = Resource.create({"service.name": "amt-backend"})
        self._tracer_provider = TracerProvider(resource=resource)
        if span_exporter is not None:
            self._tracer_provider.add_span_processor(SimpleSpanProcessor(_FilteringExporter(span_exporter)))
        views = [View(instrument_name="amt.*", attribute_keys=set(ALLOWED_ATTRIBUTES))]
        readers = [metric_reader] if metric_reader is not None else []
        self._meter_provider = MeterProvider(resource=resource, metric_readers=readers, views=views)
        meter = self._meter_provider.get_meter("amt")
        self._turns = meter.create_counter("amt.turns")
        self._transitions = meter.create_counter("amt.ladder.transitions")
        self._errors = meter.create_counter("amt.errors")
        self._tokens = meter.create_counter("amt.model.tokens")
        self._cost = meter.create_counter("amt.model.cost_usd")
        self._duration = meter.create_histogram("amt.span.duration_ms")
        self._tracer = self._tracer_provider.get_tracer("amt")

    def _streams(self, exporter: str, out_dir: Path | None) -> tuple[IO[str] | None, IO[str] | None]:
        if exporter == "console":
            return sys.stderr, sys.stderr
        if exporter == "file":
            if out_dir is None:
                raise ValueError("file exporter needs a directory")
            out_dir.mkdir(parents=True, exist_ok=True)
            span_f = (out_dir / "spans.jsonl").open("a", encoding="utf-8")
            metric_f = (out_dir / "metrics.jsonl").open("a", encoding="utf-8")
            self._files += [span_f, metric_f]
            return span_f, metric_f
        return None, None

    def pseudonym(self, session_id: str) -> str:
        return hashlib.sha256(self._salt + session_id.encode()).hexdigest()[:12]

    @contextmanager
    def span(self, name: str, **attrs: Any) -> Iterator[_SpanHandle]:
        handle = _SpanHandle()
        handle.attrs.update(attrs)
        if not self.enabled or name not in SPAN_NAMES:
            yield handle
            return
        start = time.perf_counter()
        # record_exception and set_status_on_exception off: exception messages can quote input
        with self._tracer.start_as_current_span(
            name, record_exception=False, set_status_on_exception=False
        ) as sp:
            try:
                yield handle
            except Exception as exc:
                handle.attrs["amt.error_type"] = type(exc).__name__
                raise
            finally:
                handle.attrs["amt.duration_ms"] = round((time.perf_counter() - start) * 1000, 3)
                clean = filter_attributes(handle.attrs)
                sp.set_attributes(clean)
                self._duration.record(clean["amt.duration_ms"], _metric_attrs(clean, name))  # type: ignore[arg-type]

    def turn(self, session_id: str, lang: str, trigger: str) -> Any:
        self._count("_turns", 1, {"amt.lang": lang, "amt.trigger": trigger})
        return self.span(
            "tutor.turn",
            **{"amt.session": self.pseudonym(session_id), "amt.lang": lang, "amt.trigger": trigger},
        )

    def model_call(self, tokens: int, cost_usd: float = 0.0) -> None:
        with self.span("model.call", **{"amt.tokens": tokens, "amt.cost_usd": cost_usd}):
            pass
        self._count("_tokens", tokens, {})
        self._count("_cost", cost_usd, {})

    def ladder_transition(self, old: int, new: int) -> None:
        attrs = {"amt.event": "rung_transition", "amt.rung_from": old, "amt.rung_to": new}
        with self.span("ladder.transition", **attrs):
            pass
        self._count("_transitions", 1, attrs)

    def error(self, kind: str) -> None:
        with self.span("error", **{"amt.error_type": kind}):
            pass
        self._count("_errors", 1, {"amt.error_type": kind})

    def _count(self, counter: str, amount: float, attrs: dict[str, Any]) -> None:
        if self.enabled:
            getattr(self, counter).add(amount, filter_attributes(attrs))

    def flush(self) -> None:
        if self._tracer_provider is not None:
            self._tracer_provider.force_flush()
        if self._meter_provider is not None:
            self._meter_provider.force_flush()
        for f in self._files:
            f.flush()

    def shutdown(self) -> None:
        self.flush()
        if self._tracer_provider is not None:
            self._tracer_provider.shutdown()
        if self._meter_provider is not None:
            self._meter_provider.shutdown()
        for f in self._files:
            f.close()
        self._files.clear()


def _metric_attrs(clean: Mapping[str, Any], name: str) -> dict[str, Any]:
    return {"amt.event": name}


_current = Telemetry("none")


def get_telemetry() -> Telemetry:
    return _current


def configure(telemetry: Telemetry) -> Telemetry:
    """Install the process-wide instance (create_app calls this). Shuts the previous one down."""
    global _current
    old, _current = _current, telemetry
    old.shutdown()
    return telemetry
