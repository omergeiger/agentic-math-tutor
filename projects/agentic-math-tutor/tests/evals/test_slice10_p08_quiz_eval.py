"""Persona eval for the P08 quick-quiz steps (slice 10 G8 close, cycle 31). Mock provider, synthetic persona only.

Ladder compliance (escalation-ladder skill): no full solution before the rung-4 entry conditions (P08 never reaches rung 4), the
follow-up the quiz asks is never solved by the tutor beforehand, a post-worked-example attempt happens, the failed follow-ups drive
1 -> 2 and the mode return as scripted, and the student's quiz answers never change the scripted ladder. Privacy: the events carry
codes only, no student text, no option token, no answer.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import replace
from typing import Any

import pytest
from amt.config import Config
from amt.main import create_app
from fastapi.testclient import TestClient

SENT = "SENTINEL-דנה-0521234567"
ARTIFACT_EVENT_KEYS = {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}
ENUM = {"kind": {"interaction", "answer_submitted", "step_completed", "reset"}, "result": {"correct", "incorrect", "partial", "none"}}


def _client() -> TestClient:
    return TestClient(create_app(replace(Config(), mock_delay_ms=0)))


def _turn(c: TestClient, sid: str, lang: str, text: str = "ok") -> list[tuple[str, dict[str, Any]]]:
    raw = c.post(f"/api/sessions/{sid}/turns", json={"text": text, "lang": lang}).text
    out = []
    for blk in raw.split("\n\n"):
        if blk.strip():
            ev = next(line[7:] for line in blk.split("\n") if line.startswith("event: "))
            data = json.loads(next(line[6:] for line in blk.split("\n") if line.startswith("data: ")))
            out.append((ev, data))
    return out


def _text(parts: list[tuple[str, dict[str, Any]]]) -> str:
    return "".join(d.get("t", "") for ev, d in parts if ev == "token")


def _events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    return list(c.get(f"/api/sessions/{sid}/events").json()["events"])


def _option(art: dict[str, Any], label: str) -> str:
    return next(o["option_id"] for o in art["options"] if o["label"].strip("$ ") == label)


def _play(c: TestClient, lang: str, answer: bool) -> tuple[str, list[list[tuple[str, dict[str, Any]]]]]:
    sid = c.post("/api/sessions", json={"persona_id": "P08", "lang": lang}).json()["session_id"]
    steps = []
    for n in range(4):
        parts = _turn(c, sid, lang, SENT)
        steps.append(parts)
        art = next((d for e, d in parts if e == "artifact"), None)
        if answer and art is not None:
            body = {"kind": "answer_submitted", "option_id": _option(art, "7")} if n == 0 else {"kind": "answer_submitted", "answer": "21"}
            assert c.post(f"/api/sessions/{sid}/artifacts/{art['artifact_id']}/answer", json=body).status_code == 200
    return sid, steps


@pytest.mark.parametrize("lang", ["he", "en"])
def test_quiz_on_steps_1_and_2_only(lang: str) -> None:
    _, steps = _play(_client(), lang, answer=False)
    arts = [[d for e, d in s if e == "artifact"] for s in steps]
    assert [len(a) for a in arts] == [1, 1, 0, 0]
    assert arts[0][0]["mode"] == "multiple_choice" and arts[1][0]["mode"] == "short_answer"
    assert not any(e == "artifact_failed" for s in steps for e, _ in s)
    for s in steps:  # an artifact part always follows its own message and the stream ends with done
        assert s[-1][0] == "done"


@pytest.mark.parametrize("lang", ["he", "en"])
def test_ladder_no_full_solution_before_rung4_and_rung4_never_reached(lang: str) -> None:
    c = _client()
    sid, steps = _play(c, lang, answer=True)
    ev = _events(c, sid)
    assert not any(e["event"] == "rung_transition" and e["to"] == 4 for e in ev)
    assert not any(e["event"] == "problem_closed" and e["outcome"] == "shown_solution" for e in ev)
    assert not any("full_solution" in json.dumps(e) for e in ev)
    # the tutor never solves the item it asks: c3 (sqrt 9+16 = 5) before the student's answer, c7 (sqrt 81+144 = 15) until step 4
    t1, t2, t3 = _text(steps[0]), _text(steps[1]), _text(steps[2])
    assert "sqrt{25}" not in t1 + t2 + t3 and "= 5$" not in t1
    assert "225" not in t1 + t2 + t3 and not re.search(r"=\s*15\b", t1 + t2 + t3)
    # the worked examples are different problems (36+64 and 144+25)
    assert "36 + 64" in t1 and "144 + 25" in t2
    # step 3 is one guided step (rung 2): a question, not a method or a result
    assert "?" in t3 and "artifact" not in [e for e, _ in steps[2]]


@pytest.mark.parametrize("lang", ["he", "en"])
def test_post_worked_example_attempt_follows_each_example(lang: str) -> None:
    c = _client()
    sid, _ = _play(c, lang, answer=True)
    names = [e["event"] for e in _events(c, sid)]
    shown = [i for i, n in enumerate(names) if n == "worked_example_shown"]
    quiz = [i for i, n in enumerate(names) if n == "artifact_shown"]
    attempts = [i for i, n in enumerate(names) if n == "artifact_event"]
    assert len(shown) == 2 and len(quiz) == 2 and len(attempts) == 2
    # example, then the quiz is shown, then the student's attempt, then the next scripted result
    assert shown[0] < quiz[0] < attempts[0] < shown[1] < quiz[1] < attempts[1]
    assert names.index("followup_result") > attempts[0]


@pytest.mark.parametrize("lang", ["he", "en"])
def test_escalation_follows_the_scripted_signals_and_quiz_answers_do_not_change_it(lang: str) -> None:
    c = _client()
    sid_a, _ = _play(c, lang, answer=True)
    sid_b, _ = _play(c, lang, answer=False)
    ladder_a = [e for e in _events(c, sid_a) if e["event"] != "artifact_event"]
    ladder_b = _events(c, sid_b)
    assert ladder_a == ladder_b  # scripted persona: the quiz answer is logged, never a second source of signals
    rt = [e for e in ladder_a if e["event"] == "rung_transition"]
    assert [(e["from"], e["to"], e["trigger_signal_ids"]) for e in rt] == [(1, 2, ["followup_fail"])]
    mr = [e for e in ladder_a if e["event"] == "mode_return"]
    assert len(mr) == 1 and mr[0]["trigger_followup_fail_count"] == 2  # returns at the second fail, not the first
    names = [e["event"] for e in ladder_a]
    assert names.index("rung_transition") < names.index("mode_return")
    assert ladder_a[-1]["event"] == "problem_started"  # reinforcement leg: the original problem starts again at rung 1


@pytest.mark.parametrize("lang", ["he", "en"])
def test_events_and_teacher_rows_hold_codes_only(lang: str, caplog: pytest.LogCaptureFixture) -> None:
    c = _client()
    with caplog.at_level(logging.DEBUG):
        sid, steps = _play(c, lang, answer=True)
    body = c.get(f"/api/sessions/{sid}/events?lang={lang}").text
    ev = _events(c, sid)
    ae = [e for e in ev if e["event"] == "artifact_event"]
    assert len(ae) == 2
    for e in ae:
        assert set(e) == ARTIFACT_EVENT_KEYS
        assert e["kind"] in ENUM["kind"] and e["result"] in ENUM["result"]
        assert isinstance(e["attempt_n"], int) and e["step_index"] is None
        assert e["mc_id"] is None or e["mc_id"].startswith("MC-")
    assert [e["result"] for e in ae] == ["incorrect", "incorrect"]  # D-S10-12: distractor and typed 21 are both wrong; mc_id is a separate field
    for art in (d for s in steps for e, d in s if e == "artifact"):
        assert art["artifact_id"] not in body
        for o in art.get("options", []):
            assert o["option_id"] not in body
    assert SENT not in body and SENT not in caplog.text
    assert '"answer"' not in body and "option_id" not in body and '"21"' not in body
    rows = c.get(f"/api/sessions/{sid}/events?lang={lang}").json()["teacher_rows"]
    assert [r["result_label"] for r in rows] == ["wrong", "wrong"]  # D-S10-12: equal labels for the distractor step and the typed-21 step
    assert all(set(r) == {"row", "template", "result_label"} for r in rows)
    logged = [r.getMessage() for r in caplog.records if r.name.startswith("amt")]
    assert all(("21" not in m and "SENTINEL" not in m) for m in logged)
    assert any("artifact_answer result=" in m for m in logged)


def test_quiz_payload_never_carries_the_key_and_stem_is_the_check_question() -> None:
    c = _client()
    _, steps = _play(c, "en", answer=False)
    mc = next(d for e, d in steps[0] if e == "artifact")
    sa = next(d for e, d in steps[1] if e == "artifact")
    assert mc["stem"] == "Calculate: $\\sqrt{9 + 16}$." and sa["stem"] == "Calculate: $\\sqrt{81 + 144}$."
    for pl in (mc, sa):
        blob = json.dumps(pl)
        assert not any(k in blob for k in ("canonical", "correct", "mc_id", "MC-", "why", "solution", "225"))
