"""Slice 8 QA: adversarial checks on the D-S7-01 / D-S7-02 fixes. Mock only, synthetic steps, ids only."""

from __future__ import annotations

import copy
from dataclasses import replace
from typing import Any

import pytest
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.tutor.agent import TutorAgent
from amt.tutor.results import check_results, normalize_result
from amt.tutor.script import Step
from amt.tutor.state import TutorState

CFG = replace(Config(), mock_delay_ms=0)


def _agent() -> TutorAgent:
    return TutorAgent(None, Curriculum(CFG.curriculum_dir, CFG.curriculum_version))  # type: ignore[arg-type]


def _step(rung_after: int, expect: tuple[dict[str, Any], ...]) -> Step:
    return Step(1, None, rung_after, (), (), (), expect)


@pytest.mark.parametrize("pos", [0, 1, 2])
def test_bad_word_at_any_position_in_a_multi_event_step_mutates_nothing(pos: int) -> None:
    good: list[dict[str, Any]] = [
        {"event": "signal", "signal_id": "wrong_streak", "counter_value": 1},
        {"event": "check_question", "result": "fail", "attempt_number": 1},
    ]
    good.insert(pos, {"event": "followup_result", "result": "zzwordzz"})
    st = TutorState()
    st.rung, st.problem_open, st.after_solution = 3, True, True
    before = copy.deepcopy(st)
    with pytest.raises(ValueError) as ei:
        _agent()._apply(st, "P05", _step(1, tuple(good)))
    assert "zzwordzz" not in str(ei.value) and st == before


@pytest.mark.parametrize("bad", [True, False, 0, 1.5, b"fail", ["fail"], {"a": 1}, ("fail",)])
def test_non_string_results_raise_content_free(bad: Any) -> None:
    with pytest.raises(ValueError) as ei:
        check_results([{"event": "check_question", "result": bad}])
    assert "result must be a string" in str(ei.value)


@pytest.mark.parametrize("word", ["  FAIL ", "Pass", "\tSuccess\n", "PARTIAL", "None"])
def test_case_and_whitespace_normalize_in_check_results(word: str) -> None:
    assert check_results([{"event": "x", "result": word}]) == [normalize_result(word)]


@pytest.mark.parametrize("word", ["", "   ", "fail ure", "fail​", "ＦＡＩＬ", "correct,incorrect"])
def test_empty_and_lookalike_words_rejected(word: str) -> None:
    with pytest.raises(ValueError):
        check_results([{"event": "x", "result": word}])


def test_events_without_result_and_none_result_are_accepted() -> None:
    assert check_results([{"event": "signal"}, {"event": "x", "result": None}]) == ["none"]
