"""D-S3-03 (curriculum v0.7): the 3 -> 1 exit after a full solution carries exactly one trigger id. Mock only, no network."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.tutor.agent import TutorAgent
from amt.tutor.script import Step
from amt.tutor.state import TutorState

CFG = replace(Config(), mock_delay_ms=0)


@pytest.fixture(scope="module")
def cur() -> Curriculum:
    return Curriculum(CFG.curriculum_dir, CFG.curriculum_version)


def _agent(cur: Curriculum) -> TutorAgent:
    return TutorAgent(None, cur)  # type: ignore[arg-type]  # _apply never touches the script book


def _step(rung_after: int, expect: tuple[dict[str, Any], ...] = ()) -> Step:
    return Step(
        after_turn=1,
        trigger=None,
        rung_after=rung_after,
        tags=(),
        messages=(),
        trigger_signal_ids=(),
        expect=expect,
    )


def _after_solution_state() -> TutorState:
    s = TutorState()
    s.rung, s.after_solution, s.problem_open = 4, True, True
    return s


def _moves(state: TutorState) -> list[tuple[int, int, list[str]]]:
    return [
        (e["from"], e["to"], e["trigger_signal_ids"]) for e in state.events if e["event"] == "rung_transition"
    ]


def test_version_is_pinned_to_v08(cur: Curriculum) -> None:
    assert cur.version == "0.8"  # v0.8 keeps the v0.7 check_wrong_first_answer id
    assert "check_wrong_first_answer" in cur.transition_reasons.engine_derived


def test_wrong_first_check_answer_exits_three_to_one_with_its_own_id(cur: Curriculum) -> None:
    st = _after_solution_state()
    _agent(cur)._apply(
        st, "P05", _step(1, ({"event": "check_question", "result": "incorrect", "attempt_number": 1},))
    )
    assert _moves(st) == [(3, 1, ["check_wrong_first_answer"])]
    assert st.after_solution is False and st.rung == 1


def test_correct_first_check_answer_keeps_unaided_correct_step(cur: Curriculum) -> None:
    st = _after_solution_state()
    _agent(cur)._apply(
        st, "P05", _step(1, ({"event": "check_question", "result": "correct", "attempt_number": 1},))
    )
    assert _moves(st) == [(3, 1, ["unaided_correct_step"])]


@pytest.mark.parametrize("sid", ["help_request", "negative_reply"])
def test_signal_before_any_answer_leaves_state_three_with_that_id(cur: Curriculum, sid: str) -> None:
    st = _after_solution_state()
    _agent(cur)._apply(st, "P05", _step(1, ({"event": "signal", "signal_id": sid, "counter_value": 1},)))
    assert _moves(st) == [(3, 1, [sid])]


def test_wrong_check_after_a_normal_solve_logs_no_transition(cur: Curriculum) -> None:
    st = TutorState()
    st.rung, st.problem_open = 1, True  # no full solution, so no state 3
    _agent(cur)._apply(
        st, "P01", _step(1, ({"event": "check_question", "result": "incorrect", "attempt_number": 1},))
    )
    assert _moves(st) == []


def test_p05_replay_still_ends_with_unaided_correct_step() -> None:
    app = create_app(CFG)  # the scripted P05 answers the check correctly
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": "P05"}).json()["session_id"]
    for _ in range(12):
        assert c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).status_code == 200
    moves = _moves(app.state.store.get(sid).tutor)
    assert moves[-1] == (3, 1, ["unaided_correct_step"])
    assert all("check_wrong_first_answer" not in m[2] for m in moves)


def test_stone_return_logs_no_transition_even_when_the_stone_is_failed(cur: Curriculum) -> None:
    """D-S5-01: 3a back to the stopped guided step (rung 2) is not a rung_transition, and never `unaided_correct_step`."""
    st = TutorState()
    st.rung, st.problem_open = 3, True  # on the stepping stone, no full solution yet
    _agent(cur)._apply(st, "P05", _step(2))
    assert _moves(st) == []
    assert st.rung == 2


def test_p05_replay_has_no_three_to_two_transition() -> None:
    app = create_app(CFG)
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": "P05"}).json()["session_id"]
    for _ in range(12):
        assert c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).status_code == 200
    moves = _moves(app.state.store.get(sid).tutor)
    assert [(a, b) for a, b, _ in moves] == [(1, 2), (2, 3), (2, 4), (4, 3), (3, 1)]
    assert all(m[2] for m in moves)
