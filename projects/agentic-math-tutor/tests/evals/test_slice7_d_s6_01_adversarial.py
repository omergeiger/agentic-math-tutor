"""Slice 7 QA: adversarial checks on the D-S6-01 fix and results.py (6b, D4/D9). Mock only, synthetic steps, ids only."""

from __future__ import annotations

import copy
import logging
from dataclasses import replace
from typing import Any

import pytest
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.tutor.agent import TutorAgent
from amt.tutor.script import Step
from amt.tutor.state import TutorState

CFG = replace(Config(), mock_delay_ms=0)


def _agent() -> TutorAgent:
    return TutorAgent(None, Curriculum(CFG.curriculum_dir, CFG.curriculum_version))  # type: ignore[arg-type]


def _step(rung_after: int, expect: tuple[dict[str, Any], ...] = ()) -> Step:
    return Step(1, None, rung_after, (), (), (), expect)


def _after_solution() -> TutorState:
    s = TutorState()
    s.rung, s.after_solution, s.problem_open = 4, True, True
    return s


def _moves(st: TutorState) -> list[tuple[int, int, list[str]]]:
    return [
        (e["from"], e["to"], e["trigger_signal_ids"])
        for e in st.events
        if e["event"] == "rung_transition"
    ]


def _check(result: Any, attempt: int = 1) -> dict[str, Any]:
    return {"event": "check_question", "result": result, "attempt_number": attempt}


def _sig(sid: str, n: int = 1) -> dict[str, Any]:
    return {"event": "signal", "signal_id": sid, "counter_value": n}


def test_a_partial_none_partial_then_incorrect_one_exit_no_rung4() -> None:
    st, a = _after_solution(), _agent()
    for r in ("partial", "none", "partial"):
        a._apply(st, "P05", _step(3, (_check(r),)))
        assert st.after_solution is True and st.rung == 3
    a._apply(st, "P05", _step(1, (_check("fail"),)))
    assert _moves(st) == [(3, 1, ["check_wrong_first_answer"])]
    assert st.after_solution is False and all(m[1] != 4 for m in _moves(st))


def test_b_partial_then_correct_is_unaided_and_partial_then_help_request_uses_signal_id() -> (
    None
):
    st, a = _after_solution(), _agent()
    a._apply(st, "P05", _step(3, (_check("partial"),)))
    a._apply(st, "P05", _step(1, (_check("success"),)))
    assert _moves(st) == [(3, 1, ["unaided_correct_step"])]
    st2 = _after_solution()
    a._apply(st2, "P05", _step(3, (_check("none"),)))
    a._apply(st2, "P05", _step(1, (_sig("help_request"),)))
    assert _moves(st2) == [(3, 1, ["help_request"])]


def test_b2_partial_with_signal_in_same_step_does_not_keep_state() -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_check("partial"), _sig("negative_reply"))))
    assert st.after_solution is False and _moves(st) == [(3, 1, ["negative_reply"])]


def test_b3_partial_without_after_solution_never_sets_post_solution_state() -> None:
    st = TutorState()
    st.rung, st.problem_open = 3, True
    _agent()._apply(st, "P05", _step(3, (_check("partial"),)))
    assert st.after_solution is False


def test_c_mixed_results_in_one_step_are_not_non_final() -> None:
    st = _after_solution()
    _agent()._apply(st, "P05", _step(1, (_check("partial"), _check("incorrect", 2))))
    assert _moves(st) == [(3, 1, ["check_wrong_first_answer"])]


def test_d_followup_result_wrongness_and_pending_flag() -> None:
    a = _agent()
    for word, pending in [
        ("fail", True),
        ("incorrect", True),
        ("success", False),
        ("partial", False),
        ("none", False),
    ]:
        st = TutorState()
        st.rung, st.problem_open = 3, True
        a._apply(st, "P05", _step(3, ({"event": "followup_result", "result": word},)))
        assert st.followup_pending is pending, word


def test_e_unknown_word_raises_and_leaves_partial_state_in_apply() -> None:
    """Documents runtime behaviour: the engine mutates state before raising (caller must roll back, routes.py does)."""
    st = TutorState()
    st.rung, st.problem_open = 3, True
    before = copy.deepcopy(st)
    ex = (_sig("wrong_streak"), {"event": "followup_result", "result": "wrong"})
    with pytest.raises(ValueError) as ei:
        _agent()._apply(st, "P05", _step(3, ex))
    assert (
        "wrong" in str(ei.value)
    )  # message echoes the raw word: a script id today, content if a model/student ever supplied it
    assert (
        st != before
    )  # D-S7-02 evidence: _apply is not atomic, the signal event was recorded before the raise


@pytest.mark.parametrize("bad", [True, 1, ["fail"], {"a": 1}])
def test_f_non_string_results_raise_not_coerce(bad: Any) -> None:
    with pytest.raises(ValueError):
        _agent()._apply(_after_solution(), "P05", _step(1, (_check(bad),)))


def test_g_logs_carry_no_message_content(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    st = _after_solution()
    _agent()._apply(st, "P05", _step(3, (_check("partial"),)))
    assert (
        caplog.records == []
    )  # the engine logs nothing on its own; events are coded dicts only
    assert all(
        set(e)
        <= {
            "event",
            "from",
            "to",
            "trigger_signal_ids",
            "result",
            "attempt_number",
            "signal_id",
            "counter_value",
        }
        for e in st.events
    )
