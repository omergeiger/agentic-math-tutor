"""quick-quiz wired into chat (mock provider only): SSE artifact part, answer endpoint, events endpoint, teacher rows.

The shipped scripts carry no quick-quiz message, so these tests copy the mock script into a temp data dir and attach one to a
scripted step. No network, no real model, synthetic personas only.
"""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.artifacts import quick_quiz as qq
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.session.store import MAX_ARTIFACTS_PER_SESSION, Session

BASE = replace(Config(), mock_delay_ms=0)
SHIPPED = BASE.data_dir
QUIZ = {"template": "quick-quiz", "mode": "multiple_choice", "from_problem": "prob-ie-c3"}
LABELS = Curriculum(BASE.curriculum_dir, BASE.curriculum_version).artifact_label_map


def _client(tmp_path: Path, persona: str, artifact: dict[str, Any], step: int = 0) -> TestClient:
    doc = yaml.safe_load((SHIPPED / "mock_replies.yaml").read_text(encoding="utf-8"))
    doc = copy.deepcopy(doc)
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == persona)
    sc["steps"][step]["messages"][0]["artifact"] = artifact
    (tmp_path / "mock_replies.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    (tmp_path / "teacher_strings.yaml").write_text(
        (SHIPPED / "teacher_strings.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    return TestClient(create_app(replace(BASE, data_dir=tmp_path)))


def _sse(text: str) -> list[tuple[str, Any]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n")
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def _start(
    c: TestClient, persona: str, lang: str = "en", turns: int = 1
) -> tuple[str, list[tuple[str, Any]]]:
    sid = c.post("/api/sessions", json={"persona_id": persona, "lang": lang}).json()["session_id"]
    for _ in range(turns):
        r = c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": lang})
    return sid, _sse(r.text)


@pytest.fixture
def quiz(tmp_path: Path) -> tuple[TestClient, str, dict[str, Any]]:
    c = _client(tmp_path, "P05", QUIZ)
    sid, parts = _start(c, "P05")
    payload = next(d for n, d in parts if n == "artifact")
    return c, sid, payload


def _answer(c: TestClient, sid: str, aid: str, **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": "answer_submitted", **body})


def test_artifact_part_follows_its_message_and_has_no_key(
    quiz: tuple[TestClient, str, dict[str, Any]],
) -> None:
    c, sid, payload = quiz
    assert payload["template_id"] == "quick-quiz" and payload["mode"] == "multiple_choice"
    assert len(payload["options"]) == 3
    blob = json.dumps(payload)
    for leak in ("correct", "mc_id", "why", "MC-", "reveal", "canonical"):
        assert leak not in blob
    assert all(o["option_id"].startswith("o_") for o in payload["options"])


def test_part_order_message_tokens_artifact_done(tmp_path: Path) -> None:
    c = _client(tmp_path, "P05", QUIZ)
    _, parts = _start(c, "P05")
    names = [n for n, _ in parts]
    assert names[0] == "message_start" and names[-1] == "done"
    assert names.index("artifact") == len(names) - 2  # right after the last token of its bubble
    assert "token" in names[: names.index("artifact")]


def test_shown_event_is_logged_and_the_events_endpoint_has_no_row_yet(
    quiz: tuple[TestClient, str, dict[str, Any]],
) -> None:
    c, sid, _ = quiz
    body = c.get(f"/api/sessions/{sid}/events").json()
    assert any(e["event"] == "artifact_shown" and e["template_id"] == "quick-quiz" for e in body["events"])
    assert body["teacher_rows"] == []  # artifact_shown alone is not a row (not_rows)


def test_wrong_then_correct_answers_give_teacher_rows(quiz: tuple[TestClient, str, dict[str, Any]]) -> None:
    c, sid, payload = quiz
    art = next(a for a in _session(c, sid).artifacts.values())
    wrong = next(t for t, _, ok in art.options if not ok)
    right = next(t for t, _, ok in art.options if ok)
    r1 = _answer(c, sid, payload["artifact_id"], option_id=wrong)
    assert r1.status_code == 200 and r1.json() == {"result": "incorrect"}
    assert _answer(c, sid, payload["artifact_id"], option_id=right).json() == {"result": "correct"}
    body = c.get(f"/api/sessions/{sid}/events").json()
    assert body["teacher_rows"] == [
        {"row": "artifact_interaction", "template": "Quick question", "result_label": LABELS["wrong"]},
        {"row": "artifact_interaction", "template": "Quick question", "result_label": LABELS["correct"]},
    ]
    ev = [e for e in body["events"] if e["event"] == "artifact_event"]
    assert [e["result"] for e in ev] == ["incorrect", "correct"] and [e["attempt_n"] for e in ev] == [1, 2]
    blob = json.dumps(body["teacher_rows"])
    for forbidden in ("attempt", "mc_id", "MC-", "kind", "step_index", wrong, right):
        assert forbidden not in blob
    assert _answer(c, sid, payload["artifact_id"], option_id=right).status_code == 422  # locked after correct


def test_teacher_row_language_follows_the_session(tmp_path: Path) -> None:
    c = _client(tmp_path, "P05", QUIZ)
    sid, parts = _start(c, "P05", "he")
    payload = next(d for n, d in parts if n == "artifact")
    art = next(iter(_session(c, sid).artifacts.values()))
    _answer(c, sid, payload["artifact_id"], option_id=art.options[0][0])
    he = c.get(f"/api/sessions/{sid}/events").json()["teacher_rows"][0]["template"]
    en = c.get(f"/api/sessions/{sid}/events", params={"lang": "en"}).json()["teacher_rows"][0]["template"]
    assert he != en and en == "Quick question"
    assert c.get(f"/api/sessions/{sid}/events", params={"lang": "fr"}).status_code == 422


def _session(c: TestClient, sid: str) -> Session:
    s = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert s is not None
    return s


def test_answer_endpoint_refusals(quiz: tuple[TestClient, str, dict[str, Any]]) -> None:
    c, sid, payload = quiz
    aid = payload["artifact_id"]
    assert _answer(c, sid, aid, option_id="o_zzzzzz").status_code == 422  # not an issued token shape
    assert _answer(c, sid, aid, option_id="o_000000").status_code == 422  # well formed but not issued
    assert _answer(c, sid, aid).status_code == 422  # nothing chosen
    assert _answer(c, sid, aid, option_id="o_000000", extra="x").status_code == 422
    assert (
        c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": "interaction"}).status_code == 422
    )
    assert _answer(c, sid, "a_nope", option_id="o_000000").status_code == 404
    assert _answer(c, "0" * 32, aid, option_id="o_000000").status_code == 410
    assert c.get(f"/api/sessions/{sid}/events").json()["teacher_rows"] == []  # refusals leave no event


def test_answer_text_is_never_stored_or_echoed(tmp_path: Path) -> None:
    item = {"template": "quick-quiz", "mode": "short_answer", "from_problem": "prob-lf-c1"}
    c = _client(tmp_path, "P05", item, step=1)  # free response needs rung 2 or more
    sid, parts = _start(c, "P05", turns=2)
    aid = next(d for n, d in parts if n == "artifact")["artifact_id"]
    secret = "SECRETSTUDENTANSWER"
    r = _answer(c, sid, aid, answer=secret)
    assert r.json() == {"result": "incorrect"} and secret not in r.text
    assert secret not in c.get(f"/api/sessions/{sid}/events").text
    assert _answer(c, sid, aid, answer="x" * 201).status_code == 422


def test_worked_example_flag_comes_from_server_state_only(tmp_path: Path) -> None:
    reveal = {"template": "quick-quiz", "mode": "reveal_answer", "from_problem": "prob-ie-c3"}
    # P05 step 1 is rung 1 in ladder mode: the reveal is refused and the failure is logged with its code
    (tmp_path / "a").mkdir()
    c = _client(tmp_path / "a", "P05", reveal)
    sid, parts = _start(c, "P05")
    assert ("artifact_failed", {"reason_code": "mode_not_allowed_at_rung"}) in parts
    assert "artifact" not in [n for n, _ in parts]
    failed = [
        e for e in c.get(f"/api/sessions/{sid}/events").json()["events"] if e["event"] == "artifact_failed"
    ]
    assert failed == [
        {"event": "artifact_failed", "template_id": "quick-quiz", "reason_code": "mode_not_allowed_at_rung"}
    ]
    # P07 step 1 enters worked-example mode on the server: the same artifact renders at rung 1
    (tmp_path / "b").mkdir()
    c2 = _client(tmp_path / "b", "P07", reveal)
    _, parts2 = _start(c2, "P07")
    shown = next(d for n, d in parts2 if n == "artifact")
    assert "reveal" in shown
    # no request field can set it
    sid2 = c2.post("/api/sessions", json={"persona_id": "P05"}).json()["session_id"]
    assert (
        c2.post(
            f"/api/sessions/{sid2}/turns", json={"text": "x", "lang": "en", "worked_example": True}
        ).status_code
        == 422
    )


def test_failed_build_rolls_back_nothing_else(tmp_path: Path) -> None:
    bad = {"template": "quick-quiz", "mode": "multiple_choice", "from_problem": "prob-does-not-exist"}
    c = _client(tmp_path, "P05", bad)
    sid, parts = _start(c, "P05")
    assert ("artifact_failed", {"reason_code": "params_invalid"}) in parts
    assert [n for n, _ in parts][-1] == "done"
    assert _session(c, sid).artifacts == {}


def test_other_templates_and_modes_are_not_rendered_yet(tmp_path: Path) -> None:
    """Slice 12 renders number-line mark_solution and show_solution only; the other modes stay text (no artifact part)."""
    c = _client(
        tmp_path, "P05", {"template": "number-line", "mode": "compare_points", "from_problem": "prob-ie-02"}
    )
    _, parts = _start(c, "P05")
    assert "artifact" not in [n for n, _ in parts] and "artifact_failed" not in [n for n, _ in parts]


def test_a_failed_turn_leaves_no_ghost_row(tmp_path: Path) -> None:
    c = _client(tmp_path, "P05", QUIZ)
    sid, _ = _start(c, "P05")
    assert c.get(f"/api/sessions/{sid}/events").json()["teacher_rows"] == []


def test_unscripted_session_answer_feeds_wrong_streak(tmp_path: Path) -> None:
    c = TestClient(create_app(replace(BASE)))
    sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    s = _session(c, sid)
    art = qq.build(Curriculum(BASE.curriculum_dir, BASE.curriculum_version).item("prob-ie-c3"), "en", 1)
    s.add_artifact(art)
    wrong = next(t for t, _, ok in art.options if not ok)
    assert _answer(c, sid, art.artifact_id, option_id=wrong).json() == {"result": "incorrect"}
    sig = [e for e in c.get(f"/api/sessions/{sid}/events").json()["events"] if e["event"] == "signal"]
    assert [(e["signal_id"], e["counter_value"]) for e in sig] == [("wrong_streak", 1)]


def test_scripted_session_answer_does_not_double_log_signals(
    quiz: tuple[TestClient, str, dict[str, Any]],
) -> None:
    c, sid, payload = quiz
    art = next(iter(_session(c, sid).artifacts.values()))
    before = [e for e in c.get(f"/api/sessions/{sid}/events").json()["events"] if e["event"] == "signal"]
    _answer(c, sid, payload["artifact_id"], option_id=next(t for t, _, ok in art.options if not ok))
    after = [e for e in c.get(f"/api/sessions/{sid}/events").json()["events"] if e["event"] == "signal"]
    assert before == after


def test_session_cap_and_end(tmp_path: Path) -> None:
    c = TestClient(create_app(replace(BASE)))
    sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    s = _session(c, sid)
    item = Curriculum(BASE.curriculum_dir, BASE.curriculum_version).item("prob-ie-c3")
    ids = []
    for _ in range(MAX_ARTIFACTS_PER_SESSION + 3):
        a = qq.build(item, "en", 1)
        s.add_artifact(a)
        ids.append(a.artifact_id)
    assert (
        len(s.artifacts) == MAX_ARTIFACTS_PER_SESSION and ids[0] not in s.artifacts and ids[-1] in s.artifacts
    )
    c.post(f"/api/sessions/{sid}/end")
    assert _answer(c, sid, ids[-1], option_id="o_000000").status_code == 410


# ----- teacher projection (Amendments 3 and 4) ----------------------------------------------------------------------


def _ev(**kw: Any) -> dict[str, Any]:
    return {"event": "artifact_event", "template_id": "quick-quiz", "mc_id": None, "step_index": None, **kw}


NAMES = {"quick-quiz": "Quick question"}


def test_interaction_and_step_completed_produce_no_row() -> None:
    events = [
        _ev(kind="interaction", result="none", attempt_n=1),
        _ev(kind="step_completed", result="none", attempt_n=1),
        _ev(
            kind="interaction", result="correct", attempt_n=1
        ),  # even a stray result: only answer_submitted is labelled
        _ev(kind="step_completed", result="incorrect", attempt_n=1),
        _ev(kind="answer_submitted", result="none", attempt_n=1),
    ]
    assert qq.teacher_rows(events, NAMES, LABELS) == []
    for e in events:
        assert qq.teacher_row(e, "Q", LABELS) is None


def test_mixed_session_rows_only_for_labelled_outcomes() -> None:
    events = [
        {"event": "problem_started", "problem_seq": 1},
        {"event": "artifact_shown", "template_id": "quick-quiz"},
        _ev(kind="interaction", result="none", attempt_n=1),
        _ev(kind="answer_submitted", result="partial", attempt_n=1, mc_id="MC-x"),
        _ev(kind="step_completed", result="none", attempt_n=1),
        _ev(kind="answer_submitted", result="incorrect", attempt_n=2),
        _ev(kind="reset", result="none", attempt_n=2),
        _ev(kind="answer_submitted", result="correct", attempt_n=3),
        {"event": "artifact_failed", "template_id": "quick-quiz", "reason_code": "render_error"},
        {"event": "artifact_failed", "template_id": "unknown-template", "reason_code": "render_error"},
    ]
    rows = qq.teacher_rows(events, NAMES, LABELS)
    assert [r["result_label"] for r in rows] == ["partial", "wrong", "reset", "correct", "failed_to_render"]
    for r in rows:
        assert set(r) == {"row", "template", "result_label"} and r["template"] == "Quick question"
    assert "MC-" not in json.dumps(rows)


def test_row_cap_collapses_into_one_row_with_a_count() -> None:
    events = [{"event": "problem_started", "problem_seq": 1}]
    events += [_ev(kind="answer_submitted", result="incorrect", attempt_n=i) for i in range(1, 12)]
    events += [
        {"event": "problem_started", "problem_seq": 2},
        _ev(kind="answer_submitted", result="correct", attempt_n=1),
    ]
    rows = qq.teacher_rows(events, NAMES, LABELS)
    assert len(rows) == qq.ROW_CAP_PER_PROBLEM + 1 + 1
    assert rows[8] == {"row": "artifact_interaction", "template": "Quick question", "count": 3}
    assert rows[9]["result_label"] == "correct"  # the next problem starts a fresh count


def test_label_map_comes_from_the_curriculum_v08() -> None:
    assert LABELS == {
        "correct": "correct",
        "wrong": "wrong",
        "partial": "partial",
        "reset": "reset",
        "failed": "failed_to_render",
    }
    assert qq.DEFAULT_LABEL_MAP == LABELS


def test_teacher_names_match_the_frontend_string_table() -> None:
    names = yaml.safe_load((SHIPPED / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    fe = BASE.frontend_dist.parent / "src" / "i18n"
    for lang in ("he", "en"):
        table = json.loads((fe / f"{lang}.json").read_text(encoding="utf-8"))
        assert names["quick-quiz"][lang] == table["quickQuizName"]


def test_render_failed_logs_one_content_free_event_and_a_failed_row(
    quiz: tuple[TestClient, str, dict[str, Any]],
) -> None:
    """AC-20.4: the client's text fallback is reported without a body; the teacher view shows 'failed to render'."""
    c, sid, payload = quiz
    url = f"/api/sessions/{sid}/artifacts/{payload['artifact_id']}/render-failed"
    assert c.post(url).status_code == 204
    assert c.post(url).status_code == 204  # idempotent: one event per artifact
    body = c.get(f"/api/sessions/{sid}/events").json()
    failed = [e for e in body["events"] if e["event"] == "artifact_failed"]
    assert len(failed) == 1
    assert failed[0]["template_id"] == "quick-quiz" and failed[0]["reason_code"] == "render_error"
    assert body["teacher_rows"] == [
        {"row": "artifact_interaction", "template": "Quick question", "result_label": LABELS["failed"]}
    ]
    assert c.post(f"/api/sessions/{sid}/artifacts/nope/render-failed").status_code == 404
    assert c.post("/api/sessions/zzzz/artifacts/x/render-failed").status_code == 410
