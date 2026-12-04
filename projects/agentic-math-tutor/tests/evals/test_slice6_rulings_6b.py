"""Slice 6 QA: D-S5-01 fix (P05 replay) and ladder doc v0.6 section 6b rulings (D-S5-02 same-step answer and signal,
D-S5-03 result vocabulary and `partial`). Mock only, no network, synthetic persona P05, ids and coded fields only
(loop-plugin:minors-privacy). Failing tests are reported as D-S6-xx in tests/reports/slice6-d-s5-01-gate.md; none is xfailed.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.tutor.agent import TutorAgent
from amt.tutor.script import Step
from amt.tutor.state import TutorState
from fastapi.testclient import TestClient

CFG = replace(Config(), mock_delay_ms=0)


def _agent() -> TutorAgent:
    return TutorAgent(None, Curriculum(CFG.curriculum_dir, CFG.curriculum_version))  # type: ignore[arg-type]


def _step(rung_after: int, expect: tuple[dict[str, Any], ...] = ()) -> Step:
    return Step(
        after_turn=1, trigger=None, rung_after=rung_after, tags=(), messages=(), trigger_signal_ids=(), expect=expect
    )


def _after_solution() -> TutorState:
    s = TutorState()
    s.rung, s.after_solution, s.problem_open = 4, True, True
    return s


def _moves(st: TutorState) -> list[tuple[int, int, list[str]]]:
    return [(e["from"], e["to"], e["trigger_signal_ids"]) for e in st.events if e["event"] == "rung_transition"]


def _check(result: str, attempt: int = 1) -> dict[str, Any]:
    return {"event": "check_question", "result": result, "attempt_number": attempt}


def _signal(sid: str, n: int) -> dict[str, Any]:
    return {"event": "signal", "signal_id": sid, "counter_value": n}


# ---- D-S5-01 ---------------------------------------------------------------------------------------------------------------
def test_p05_replay_has_no_three_to_two_transition_and_every_move_has_a_trigger() -> None:
    app = create_app(CFG)
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": "P05"}).json()["session_id"]
    for _ in range(12):
        assert c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).status_code == 200
    moves = _moves(app.state.store.get(sid).tutor)
    assert (3, 2) not in [(a, b) for a, b, _ in moves]
    assert all(t for _, _, t in moves)
    assert not any(t == ["unaided_correct_step"] and (a, b) != (3, 1) for a, b, t in moves)
    assert [(a, b) for a, b, _ in moves] == [(1, 2), (2, 3), (2, 4), (4, 3), (3, 1)]


# ---- D-S5-02 ---------------------------------------------------------------------------------------------------------------
def test_same_step_long_pause_and_wrong_first_check_answer_gives_one_exit_with_its_own_id() -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_signal("long_pause", 1), _check("incorrect"), _signal("wrong_streak", 1))))
    assert _moves(st) == [(3, 1, ["check_wrong_first_answer"])]
    sigs = [(e["signal_id"], e["counter_value"]) for e in st.events if e["event"] == "signal"]
    assert sigs.count(("long_pause", 1)) == 1 and ("wrong_streak", 1) in sigs  # nothing dropped
    assert all(m[1] != 4 for m in _moves(st))
    assert st.rung == 1 and st.after_solution is False


@pytest.mark.parametrize("pause_first", [True, False])
def test_same_step_event_order_does_not_change_the_exit(pause_first: bool) -> None:
    ev = (_signal("long_pause", 1), _check("incorrect")) if pause_first else (_check("incorrect"), _signal("long_pause", 1))
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, ev))
    assert _moves(st) == [(3, 1, ["check_wrong_first_answer"])]


def test_student_signal_ids_never_mix_into_the_exit_trigger_list() -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_signal("long_pause", 1), _check("incorrect"))))
    (_, _, trig), = _moves(st)
    assert trig == ["check_wrong_first_answer"]


def test_earlier_step_help_request_already_left_state_3_so_later_wrong_answer_adds_no_second_exit() -> None:
    st = _after_solution()
    a = _agent()
    a._apply(st, "P05", _step(1, (_signal("help_request", 1),)))
    assert _moves(st) == [(3, 1, ["help_request"])]
    a._apply(st, "P05", _step(1, (_check("incorrect"), _signal("wrong_streak", 1))))
    assert len(_moves(st)) == 1


def test_correct_first_answer_after_help_request_in_the_step_is_not_unaided() -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_signal("help_request", 1), _check("pass"))))
    assert _moves(st) == [(3, 1, ["help_request"])]


# ---- D-S5-03 ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("wrong", ["incorrect", "fail"])
def test_wrong_vocabulary_fires_check_wrong_first_answer(wrong: str) -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_check(wrong),)))
    assert _moves(st) == [(3, 1, ["check_wrong_first_answer"])]


@pytest.mark.parametrize("right", ["correct", "pass", "success"])
def test_right_vocabulary_maps_to_correct_and_is_unaided(right: str) -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_check(right),)))
    assert _moves(st) == [(3, 1, ["unaided_correct_step"])]


@pytest.mark.parametrize("neutral", ["partial", "none"])
def test_partial_and_none_fire_nothing(neutral: str) -> None:
    """6b: partial/none are not wrong, not correct, not an answer; the state-3 exit is decided by the first correct/incorrect."""
    st = _after_solution()
    _agent()._apply(st, "P05", _step(3, (_check(neutral),)))
    assert all("check_wrong_first_answer" not in t and "unaided_correct_step" not in t for _, _, t in _moves(st))


@pytest.mark.parametrize("neutral", ["partial", "none"])
def test_partial_then_incorrect_exits_once_as_wrong_first_answer(neutral: str) -> None:
    st = _after_solution()
    a = _agent()
    a._apply(st, "P05", _step(3, (_check(neutral),)))
    a._apply(st, "P05", _step(1, (_check("incorrect", 1),)))
    assert [m for m in _moves(st) if m[1] == 1] == [(3, 1, ["check_wrong_first_answer"])]
