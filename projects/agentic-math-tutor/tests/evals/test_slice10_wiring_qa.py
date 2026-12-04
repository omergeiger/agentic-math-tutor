"""Slice 10 wiring, QA view-model and privacy probes (cycle 14 re-gate). Mock provider, synthetic personas only.

View-model test: ADR-0007 Amendment 4, a session whose artifact events are only `interaction` and `step_completed` yields zero
artifact teacher rows, both from the pure projection and through GET /api/sessions/{sid}/events.
"""

from __future__ import annotations

import json
import logging
import pathlib
import sys
from dataclasses import replace
from typing import Any

import pytest
import yaml
from amt.artifacts import quick_quiz as qq
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from fastapi.testclient import TestClient

BASE = replace(Config(), mock_delay_ms=0)
LABELS = Curriculum(BASE.curriculum_dir, BASE.curriculum_version).artifact_label_map
NAMES = {"quick-quiz": "Quick question"}


def _ev(kind: str, result: str, n: int) -> dict[str, Any]:
    return {
        "event": "artifact_event",
        "template_id": "quick-quiz",
        "kind": kind,
        "result": result,
        "attempt_n": n,
        "step_index": None,
        "mc_id": None,
    }


def test_interaction_and_step_completed_only_yield_zero_artifact_rows() -> None:
    events = [
        {"event": "problem_started", "problem_seq": 1},
        {"event": "artifact_shown", "template_id": "quick-quiz"},
        *[_ev("interaction", "none", 1) for _ in range(5)],
        *[_ev("step_completed", "none", 1) for _ in range(5)],
        *[_ev("step_completed", "correct", 1), _ev("interaction", "incorrect", 1)],
    ]
    assert qq.teacher_rows(events, NAMES, LABELS) == []


def test_http_events_endpoint_yields_zero_artifact_rows_for_such_a_session() -> None:
    c = TestClient(create_app(BASE))
    sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    session = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    session.tutor.events.extend([_ev("interaction", "none", 1), _ev("step_completed", "none", 1)])
    body = c.get(f"/api/sessions/{sid}/events").json()
    assert body["teacher_rows"] == []
    assert sum(e["event"] == "artifact_event" for e in body["events"]) == 2  # kept in memory for the diagnostic agent
    session.tutor.events.append(_ev("answer_submitted", "correct", 1))
    assert [r["result_label"] for r in c.get(f"/api/sessions/{sid}/events").json()["teacher_rows"]] == ["correct"]


def test_teacher_rows_carry_no_forbidden_detail_for_any_kind_and_result() -> None:
    for kind in ("interaction", "answer_submitted", "step_completed", "reset"):
        for result in ("correct", "incorrect", "partial", "none"):
            for row in qq.teacher_rows([_ev(kind, result, 7)], NAMES, LABELS):
                assert set(row) == {"row", "template", "result_label"}, (kind, result, row)


# ----- privacy and server-side-key probes over the wired endpoints ---------------------------------------------------

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app" / "backend" / "tests"))
import test_quiz_wiring as w  # noqa: E402  (reuses the dev's scripted-quiz client helper, no code under test)

SECRET = "SECRETSTUDENTANSWER"


def _short(tmp_path: pathlib.Path) -> tuple[TestClient, str, dict[str, Any]]:
    item = {"template": "quick-quiz", "mode": "short_answer", "from_problem": "prob-lf-c1"}
    c = w._client(tmp_path, "P05", item, step=1)
    sid, parts = w._start(c, "P05", turns=2)
    return c, sid, next(d for n, d in parts if n == "artifact")


def test_answer_text_not_in_session_memory_events_logs_or_responses(
    tmp_path: pathlib.Path, caplog: pytest.LogCaptureFixture
) -> None:
    c, sid, pl = _short(tmp_path)
    with caplog.at_level(logging.DEBUG):
        r = w._answer(c, sid, pl["artifact_id"], answer=SECRET)
    assert r.status_code == 200 and SECRET not in r.text
    assert SECRET not in caplog.text and SECRET not in repr(w._session(c, sid))
    assert SECRET not in c.get(f"/api/sessions/{sid}/events").text
    assert SECRET not in json.dumps(w._session(c, sid).tutor.events)
    assert "artifact_answer result=incorrect" in caplog.text  # the only log line: identifiers, no content


def test_short_answer_payload_has_no_key() -> None:
    import tempfile

    c, _, pl = _short(pathlib.Path(tempfile.mkdtemp()))
    assert set(pl) == {"artifact_id", "template_id", "schema_version", "mode", "stem"}
    blob = json.dumps(pl).lower()
    for leak in ("canonical", "solution", "common_error", "mc_id", "why", "worked_example", "correct"):
        assert leak not in blob


def test_worked_example_cannot_be_set_by_query_header_or_body(tmp_path: pathlib.Path) -> None:
    reveal = {"template": "quick-quiz", "mode": "reveal_answer", "from_problem": "prob-ie-c3"}
    c = w._client(tmp_path, "P05", reveal)  # P05 step 1 is rung 1 in ladder mode
    for kw in (
        {"params": {"worked_example": "true"}},
        {"headers": {"X-Worked-Example": "1"}},
        {"json": {"text": "x", "lang": "en", "worked_example": True}},
    ):
        sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
        body = {"json": {"text": "x", "lang": "en"}, **kw}
        r = c.post(f"/api/sessions/{sid}/turns", **body)
        assert r.status_code in (200, 422)
        if r.status_code == 200:
            assert "event: artifact\n" not in r.text and "mode_not_allowed_at_rung" in r.text


def test_artifact_ids_and_option_tokens_are_session_and_artifact_scoped(tmp_path: pathlib.Path) -> None:
    c, sid, pl = _short(tmp_path)
    other = c.post("/api/sessions", json={"persona_id": "P05"}).json()["session_id"]
    assert w._answer(c, other, pl["artifact_id"], answer="2").status_code == 404  # another session cannot answer it
    assert w._answer(c, sid, pl["artifact_id"], answer="2").status_code == 200


@pytest.mark.xfail(strict=True, reason="D-S10-10: default FastAPI 422 body echoes the submitted answer text")
def test_validation_error_does_not_echo_student_text(tmp_path: pathlib.Path) -> None:
    c, sid, pl = _short(tmp_path)
    r = w._answer(c, sid, pl["artifact_id"], answer=SECRET + "x" * 200, extra=SECRET)
    assert r.status_code == 422 and SECRET not in r.text


def test_teacher_strings_have_he_and_en_names_for_every_wired_template() -> None:
    names = yaml.safe_load((BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    assert set(names) >= {"quick-quiz"}
    for t, n in names.items():
        assert set(n) == {"he", "en"} and all(n.values()), t
