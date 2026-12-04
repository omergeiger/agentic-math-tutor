"""D-S10-10: a 422 never echoes the submitted value (minors-privacy). Location and error type only."""

from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from amt.config import Config
from amt.main import create_app

SECRET = "SECRET-STUDENT-TEXT-12345"
CLIENT = TestClient(create_app(replace(Config(), mock_delay_ms=0)))


def _sid() -> str:
    return str(CLIENT.post("/api/sessions", json={"persona_id": "P08"}).json()["session_id"])


def test_422_on_turn_body_has_no_input_or_text() -> None:
    r = CLIENT.post(f"/api/sessions/{_sid()}/turns", json={"text": SECRET, "lang": "xx", "extra": SECRET})
    assert r.status_code == 422
    assert SECRET not in r.text and "input" not in r.json()["detail"][0]
    assert set(r.json()["detail"][0]) == {"loc", "type"}
    assert r.headers["cache-control"] == "no-store"


def test_422_on_answer_body_has_no_echo() -> None:
    r = CLIENT.post(
        f"/api/sessions/{_sid()}/artifacts/a_x/answer",
        json={"kind": "answer_submitted", "answer": SECRET + "x" * 200, "option_id": SECRET},
    )
    assert r.status_code == 422 and SECRET not in r.text


def test_other_errors_keep_their_shape() -> None:
    r = CLIENT.post("/api/sessions", json={"persona_id": "nope"})
    assert r.status_code == 422 and r.json() == {"detail": "unknown_persona"}
