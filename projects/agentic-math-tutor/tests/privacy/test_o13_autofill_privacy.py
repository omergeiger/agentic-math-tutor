"""O13 demo autofill privacy (loop-plugin:minors-privacy): the pre-filled reply and the deliberate-mistake cue are presenter-only.
Neither may reach any log, stdout/stderr, telemetry call or the coded events; a non-scripted (real) provider gets no autofill.
Synthetic personas only. Run: uv run --project app/backend pytest -c app/backend/pyproject.toml tests/privacy"""

from __future__ import annotations

import io
import logging
from contextlib import redirect_stderr, redirect_stdout
from typing import Any

import pytest
from fastapi.testclient import TestClient

from amt.config import load_config
from amt.main import create_app

CUE_WORDS = ("Not reversing", "אי היפוך", "deliberate mistake", "טעות מכוונת")


@pytest.mark.parametrize("lang", ["en", "he"])
def test_next_reply_and_cue_never_reach_logs_stdout_telemetry_or_events(
    lang: str, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    c = TestClient(create_app(load_config({"AMT_MOCK_DELAY_MS": "0", "AMT_CURRICULUM_VERSION": "0.9"})))
    import amt.telemetry as tel

    tele: list[Any] = []
    monkeypatch.setattr(tel.get_telemetry(), "model_call", lambda *a, **k: tele.append(("model_call", a, k)))
    out, err = io.StringIO(), io.StringIO()
    texts: list[str] = []
    cues: list[str] = []
    with caplog.at_level(logging.DEBUG), redirect_stdout(out), redirect_stderr(err):
        sid = c.post("/api/sessions", json={"lang": lang, "persona_id": "P05"}).json()["session_id"]
        for _ in range(12):
            r = c.get(f"/api/sessions/{sid}/next-reply", params={"lang": lang}).json()["reply"]
            if r is None:
                break
            texts.append(r["text"])
            if r.get("mistake"):
                cues.append(r["mistake"]["name"])
            c.post(f"/api/sessions/{sid}/turns", json={"text": r["text"], "lang": lang})
        events = repr(c.get(f"/api/sessions/{sid}/events", params={"lang": lang}).json())
    assert len(texts) == 9 and cues, "walk must reach the script end and meet deliberate mistakes"
    app_lines = [r.getMessage() for r in caplog.records if r.name.split(".")[0] not in {"httpx", "asyncio"}]
    logged = "\n".join(app_lines) + out.getvalue() + err.getvalue()
    for secret in [t for t in texts if len(t) > 6] + cues + list(CUE_WORDS):
        assert secret not in logged, secret
        assert secret not in events, secret
    assert sid not in logged
    assert all(secret not in repr(tele) for secret in cues + list(CUE_WORDS))


def test_no_autofill_for_a_non_scripted_provider() -> None:
    """A real (non-scripted) provider never pre-fills: session flag false, endpoint 404."""
    import amt.api.routes as routes

    c = TestClient(create_app(load_config({"AMT_MOCK_DELAY_MS": "0", "AMT_CURRICULUM_VERSION": "0.9"})))
    sid = c.post("/api/sessions", json={"lang": "en", "persona_id": "P05"}).json()["session_id"]
    assert c.get(f"/api/sessions/{sid}/next-reply").status_code == 200
    real = type("RealLike", (), {"is_scripted": False})()
    orig = routes._provider
    routes._provider = lambda request: real  # type: ignore[assignment]
    try:
        assert c.get(f"/api/sessions/{sid}/next-reply").status_code == 404
        assert routes._autofill_on(type("R", (), {"app": c.app})(), "P05") is False  # type: ignore[arg-type]
    finally:
        routes._provider = orig  # type: ignore[assignment]
