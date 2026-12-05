"""Slice 3 wiring: student-text signals reach the ladder events through POST /turns on an unscripted session once a free-try
problem is open (in the lobby no counter exists, matcher spec R-3). Scripted persona sessions keep their own signal events (no
double logging). No content is logged or persisted."""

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


def _open_problem(c: TestClient) -> str:
    sid = str(c.post("/api/sessions", json={"lang": "en"}).json()["session_id"])
    _turn(c, sid, "3x + 2 > 11")  # opens prob-ie-01 at rung 1
    return sid


def test_help_and_negative_replies_log_signal_events(client: TestClient) -> None:
    sid = _open_problem(client)
    _turn(client, sid, "just tell me")
    _turn(client, sid, "idk lol")
    _turn(client, sid, "idk lol")
    assert _signals(client, sid)[:3] == [("help_request", 1), ("negative_reply", 1), ("negative_reply", 2)]


def test_in_the_lobby_no_counter_exists(client: TestClient) -> None:
    sid = str(client.post("/api/sessions", json={"lang": "en"}).json()["session_id"])
    for text in ("just tell me", "idk lol", "idk lol"):
        _turn(client, sid, text)
    assert _signals(client, sid) == []  # R-3: no problem is open, so help and negative replies cannot count


def test_plain_text_and_non_candidate_answer_log_no_signal(client: TestClient) -> None:
    sid = _open_problem(client)
    _turn(client, sid, "I think the interest is added every year")
    _turn(client, sid, "7")  # not an answer of the type this step expects (an inequality): content, no signal
    assert _signals(client, sid) == []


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
    sid = _open_problem(client)
    with caplog.at_level(logging.DEBUG):
        _turn(client, sid, f"idk {SECRET}")
        _turn(client, sid, f"just tell me {SECRET}")
        _turn(client, sid, "idk")
    assert SECRET not in caplog.text
    assert SECRET not in client.get(f"/api/sessions/{sid}/events").text
    allowed = {"event", "signal_id", "counter_value", "from", "to", "trigger_signal_ids"}
    for e in _events(client, sid):
        if e["event"] in ("signal", "rung_transition"):
            assert set(e) <= allowed
