"""Slice 3 wiring: student-text signals reach the ladder events through POST /turns on an unscripted session.
Scripted persona sessions keep their own signal events (no double logging). No content is logged or persisted."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from amt.config import Config
from amt.main import create_app

CFG = replace(Config(), mock_delay_ms=0)
SECRET = "zzSECRETNAMEzz"


def _events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    r = c.get(f"/api/sessions/{sid}/events")
    assert r.status_code == 200
    ev: list[dict[str, Any]] = r.json()["events"]
    return ev


def _signals(c: TestClient, sid: str) -> list[tuple[Any, Any]]:
    return [(e["signal_id"], e["counter_value"]) for e in _events(c, sid) if e["event"] == "signal"]


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(CFG))


def _turn(c: TestClient, sid: str, text: str, **extra: Any) -> None:
    r = c.post(f"/api/sessions/{sid}/turns", json={"text": text, "lang": "en", **extra})
    assert r.status_code == 200 and "event: done" in r.text


def test_help_and_negative_replies_log_signal_events(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    _turn(client, sid, "just tell me")
    _turn(client, sid, "idk lol")
    _turn(client, sid, "idk lol")
    assert _signals(client, sid) == [("help_request", 1), ("negative_reply", 1), ("negative_reply", 2)]


def test_plain_text_and_bare_answer_without_expected_log_nothing(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    _turn(client, sid, "I think the interest is added every year")
    _turn(client, sid, "7")  # no expected answer in an unscripted session: cannot be marked wrong
    assert _events(client, sid) == []


def test_idle_checkin_registers_one_long_pause(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    r = client.post(f"/api/sessions/{sid}/turns", json={"text": "", "lang": "en", "trigger": "idle"})
    assert r.status_code == 200
    client.post(f"/api/sessions/{sid}/turns", json={"text": "", "lang": "en", "trigger": "idle"})
    assert _signals(client, sid) == [("long_pause", 1)]  # once per pause
    _turn(client, sid, "hello there")  # a sent message ends the pause
    client.post(f"/api/sessions/{sid}/turns", json={"text": "", "lang": "en", "trigger": "idle"})
    assert _signals(client, sid) == [("long_pause", 1), ("long_pause", 2)]


def test_scripted_persona_events_are_not_doubled(client: TestClient) -> None:
    twin = TestClient(create_app(CFG))
    sid = client.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    tid = twin.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    for _ in range(3):
        _turn(client, sid, "idk lol")  # a negative reply: would add events if the engine ran on a script
        _turn(twin, tid, "something else entirely")
    assert _events(client, sid) == _events(twin, tid)  # events come from the script only, not from the text


def test_no_content_logged_or_persisted(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    sid = client.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    with caplog.at_level(logging.DEBUG):
        _turn(client, sid, f"idk {SECRET}")
        _turn(client, sid, f"just tell me {SECRET}")
        _turn(client, sid, "idk")
    assert SECRET not in caplog.text
    assert SECRET not in client.get(f"/api/sessions/{sid}/events").text
    for e in _events(client, sid):
        assert set(e) <= {"event", "signal_id", "counter_value"}
