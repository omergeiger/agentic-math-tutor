"""Local telemetry (Q-OTEL a, ADR-0009 item 6): allow-list, content capture off, no content in exported output."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

from amt.config import Config, ConfigError, check_locks, load_config
from amt.main import create_app
from amt.telemetry import (
    ALLOWED_ATTRIBUTES,
    Telemetry,
    capture_message_content_enabled,
    configure,
    filter_attributes,
    get_telemetry,
)

MARKER = "ZZ-DISTINCTIVE-MARKER-4471 student says secret words"


class ListExporter(SpanExporter):
    def __init__(self) -> None:
        self.spans: list[Any] = []

    def export(self, spans: Any) -> SpanExportResult:
        self.spans.extend(spans)
        return SpanExportResult.SUCCESS


@pytest.fixture(autouse=True)
def _reset_telemetry() -> Any:
    yield
    configure(Telemetry("none"))


def test_allow_list_drops_disallowed_attributes() -> None:
    out = filter_attributes(
        {
            "amt.tokens": 5,
            "amt.event": "rung_transition",
            "message": "hello",
            "amt.text": "x",
            "gen_ai.prompt": "p",
            "http.url": "/api/sessions/abc",
            "amt.error_type": "has spaces so is free text",
            "amt.lang": ["he"],
        }
    )
    assert out == {"amt.tokens": 5, "amt.event": "rung_transition"}
    assert set(filter_attributes({k: 1 for k in ALLOWED_ATTRIBUTES})) == set(ALLOWED_ATTRIBUTES)


def test_span_and_metric_drop_disallowed_attributes() -> None:
    spans, reader = ListExporter(), InMemoryMetricReader()
    t = Telemetry(span_exporter=spans, metric_reader=reader)
    with t.span("tutor.turn", **{"amt.lang": "he", "content": MARKER, "gen_ai.completion": MARKER}):
        pass
    with t.span("not.allowed.name"):
        pass
    t.error("ValueError")
    assert [s.name for s in spans.spans] == ["tutor.turn", "error"]
    for s in spans.spans:
        assert set(s.attributes) <= ALLOWED_ATTRIBUTES
        assert not s.events
    assert MARKER not in json.dumps([dict(s.attributes) for s in spans.spans])
    assert MARKER not in reader.get_metrics_data().to_json()


def test_exporter_stage_filters_even_if_attributes_were_set_directly() -> None:
    spans = ListExporter()
    t = Telemetry(span_exporter=spans)
    assert t._tracer_provider is not None
    with t._tracer.start_as_current_span("tutor.turn") as sp:
        sp.set_attribute("prompt", MARKER)
        sp.set_attribute("amt.tokens", 3)
        sp.add_event("log", {"body": MARKER})
    assert dict(spans.spans[0].attributes) == {"amt.tokens": 3}
    assert not spans.spans[0].events


def test_exception_text_is_not_recorded() -> None:
    spans = ListExporter()
    t = Telemetry(span_exporter=spans)
    with pytest.raises(ValueError), t.span("tutor.turn"):
        raise ValueError(MARKER)
    assert MARKER not in json.dumps([s.to_json() for s in spans.spans])
    assert spans.spans[0].attributes["amt.error_type"] == "ValueError"


def test_content_capture_stays_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "true")
    Telemetry("none")
    assert capture_message_content_enabled() is False
    assert os.environ["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"] == "false"
    create_app(replace(Config(), mock_delay_ms=0))
    assert capture_message_content_enabled() is False


def test_pseudonym_is_not_the_session_id() -> None:
    t = Telemetry("none")
    assert t.pseudonym("abc") != "abc" and len(t.pseudonym("abc")) == 12
    assert t.pseudonym("abc") == t.pseudonym("abc") != Telemetry("none").pseudonym("abc")


def test_default_is_off_and_noop() -> None:
    assert Config().otel_exporter == "none"
    t = Telemetry("none")
    assert not t.enabled
    with t.turn("sid", "he", "text"):
        pass
    t.model_call(3)
    t.ladder_transition(1, 2)
    t.error("X")


def test_config_refuses_network_exporter() -> None:
    with pytest.raises(ConfigError):
        check_locks(replace(Config(), otel_exporter="otlp"))
    assert load_config({"AMT_OTEL_EXPORTER": "file"}).otel_exporter == "file"


def _run_session(client: TestClient, persona: str | None) -> None:
    body = {"persona_id": persona} if persona else {}
    sid = client.post("/api/sessions", json=body).json()["session_id"]
    for _ in range(12):
        r = client.post(f"/api/sessions/{sid}/turns", json={"text": MARKER, "lang": "he"})
        assert r.status_code == 200


@pytest.mark.parametrize("persona", [None, "P05"])
def test_marker_never_reaches_file_output(tmp_path: Path, persona: str | None) -> None:
    cfg = replace(Config(), mock_delay_ms=0, otel_exporter="file", otel_dir=tmp_path / ".otel")
    client = TestClient(create_app(cfg))
    _run_session(client, persona)
    tel = get_telemetry()
    tel.flush()
    text = (tmp_path / ".otel" / "spans.jsonl").read_text(encoding="utf-8")
    tel.shutdown()  # also writes the final metrics
    metrics = (tmp_path / ".otel" / "metrics.jsonl").read_text(encoding="utf-8")
    assert "tutor.turn" in text and "amt.turns" in metrics
    for blob in (text, metrics):
        assert "DISTINCTIVE" not in blob and "secret words" not in blob
    spans = [json.loads(line) for line in text.splitlines() if line.strip()]
    for span in spans:
        assert set(span["attributes"]) <= ALLOWED_ATTRIBUTES


def test_persona_session_emits_model_call_and_ladder_spans() -> None:
    spans, reader = ListExporter(), InMemoryMetricReader()
    client = TestClient(create_app(replace(Config(), mock_delay_ms=0)))
    configure(Telemetry(span_exporter=spans, metric_reader=reader))  # replaces the no-op create_app installed
    _run_session(client, "P05")
    names = {s.name for s in spans.spans}
    assert {"tutor.turn", "model.call"} <= names
    assert "amt.turns" in reader.get_metrics_data().to_json()
