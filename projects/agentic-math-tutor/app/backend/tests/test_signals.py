"""Slice 3 (D-S2-09): student-text signal engine, D-S2-14 trigger validation, v0.6 log conventions. Mock only, no network."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.tutor.events import EventError, make_event
from amt.tutor.signals import (
    ANSWER_ATTEMPT,
    HELP_REQUEST,
    NEGATIVE_REPLY,
    OTHER,
    SignalEngine,
    SignalRules,
    SimpleAnswerChecker,
    normalize,
)
from amt.tutor.state import TutorState

CFG = replace(Config(), mock_delay_ms=0)
# derived from the pinned curriculum's persona data, so a new persona is covered without editing this file
PERSONA_IDS = [
    p["id"]
    for p in yaml.safe_load(
        (CFG.curriculum_dir / f"v{CFG.curriculum_version}" / "personas.yaml").read_text(encoding="utf-8")
    )["personas"]
]


@pytest.fixture(scope="module")
def cur() -> Curriculum:
    return Curriculum(CFG.curriculum_dir, CFG.curriculum_version)


@pytest.fixture(scope="module")
def engine(cur: Curriculum) -> SignalEngine:
    return SignalEngine(SignalRules(cur.ladder, "standard"), cur.event_allow_list)


def _signals(state: TutorState) -> list[tuple[str, int]]:
    return [(e["signal_id"], e["counter_value"]) for e in state.events if e["event"] == "signal"]


# ---- D-S2-14: trigger ids on every rung_transition ------------------------------------------------------------------------
def test_trigger_ids_come_from_transition_reasons(cur: Curriculum) -> None:
    allow, reasons = cur.event_allow_list, cur.transition_reasons
    assert reasons.student_signals == {"wrong_streak", "long_pause", "negative_reply", "help_request"}
    assert reasons.engine_derived == {
        "followup_fail",
        "unaided_correct_step",
        "full_solution_shown",
        "check_wrong_first_answer",
    }
    for ok in (["wrong_streak"], ["long_pause", "wrong_streak"], ["full_solution_shown"]):
        make_event(allow, "rung_transition", {"from": 2, "to": 3, "trigger_signal_ids": ok}, reasons)


@pytest.mark.parametrize(
    "bad",
    [
        [],
        None,
        "wrong_streak",
        ["typo_streak"],
        ["free text leaked"],
        [1],
        ["unaided_correct_step", "wrong_streak"],
        ["followup_fail", "followup_fail"],
    ],
)
def test_bad_trigger_ids_are_refused(cur: Curriculum, bad: Any) -> None:
    with pytest.raises(EventError) as exc:
        make_event(
            cur.event_allow_list,
            "rung_transition",
            {"from": 1, "to": 2, "trigger_signal_ids": bad},
            cur.transition_reasons,
        )
    assert "free text" not in str(exc.value)  # the offending value is never echoed


def test_problem_closed_needs_a_role(cur: Curriculum) -> None:
    with pytest.raises(EventError):
        make_event(cur.event_allow_list, "problem_closed", {"outcome": "solved_alone"})
    make_event(cur.event_allow_list, "problem_closed", {"outcome": "solved_alone", "role": "check"})


def _play(persona: str) -> tuple[Any, TutorState]:
    app = create_app(CFG)
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": persona}).json()["session_id"]
    sess = app.state.store.get(sid)
    for _ in range(12):
        r = c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"})
        assert r.status_code == 200
    return app, sess.tutor


@pytest.mark.parametrize("persona", PERSONA_IDS)
def test_every_logged_transition_has_valid_triggers_and_problem_closed_has_a_role(
    persona: str, cur: Curriculum
) -> None:
    _, tutor = _play(persona)
    for e in tutor.events:
        if e["event"] == "rung_transition":
            cur.transition_reasons.validate(e["trigger_signal_ids"])
        if e["event"] == "problem_closed":
            assert e["role"] in {"main", "check", "stepping_stone"}


# ---- v0.6 log conventions ---------------------------------------------------------------------------------------------------
def test_full_solution_then_check_logs_four_to_three_then_three_to_one_once() -> None:
    _, tutor = _play("P05")
    moves = [
        (e["from"], e["to"], e["trigger_signal_ids"]) for e in tutor.events if e["event"] == "rung_transition"
    ]
    assert moves[-3:] == [
        (2, 4, ["wrong_streak"]),
        (4, 3, ["full_solution_shown"]),
        (3, 1, ["unaided_correct_step"]),
    ]
    assert sum(1 for m in moves if m[:2] == (4, 3)) == 1  # not logged twice
    closed = [e for e in tutor.events if e["event"] == "problem_closed"]
    assert closed[-1]["outcome"] == "shown_solution" and closed[-1]["role"] == "main"


def test_no_two_to_one_at_a_new_problem() -> None:
    _, tutor = _play("P08")
    names = [e["event"] for e in tutor.events]
    i = max(i for i, n in enumerate(names) if n == "problem_started")
    assert i > 0
    assert not any(
        e["event"] == "rung_transition" and (e["from"], e["to"]) == (2, 1) for e in tutor.events[i - 1 :]
    )
    assert [
        (e["from"], e["to"], e["trigger_signal_ids"]) for e in tutor.events if e["event"] == "rung_transition"
    ][0] == (1, 2, ["followup_fail"])


# ---- classifier: the 17 test vectors from ladder-config ---------------------------------------------------------------------
def test_vectors_are_the_seventeen_from_config(cur: Curriculum) -> None:
    assert len(cur.student_text_signals["test_vectors"]) == 17


def test_all_test_vectors(cur: Curriculum, engine: SignalEngine) -> None:
    for v in cur.student_text_signals["test_vectors"]:
        got, _ = engine.classify(v["text"])
        assert got == v["expect"], v["text"]


def test_cues_are_data_not_code(cur: Curriculum) -> None:
    """Remove a cue from the config copy and the class changes; the same engine code, so the cue is not hardcoded."""
    ladder = json.loads(json.dumps(cur.ladder))
    ladder["student_text_signals"]["help_request"]["cues"]["en"].remove("hint")
    ladder["student_text_signals"]["help_request"]["cues"]["en"].remove("give me a hint")
    eng = SignalEngine(SignalRules(ladder, ""), cur.event_allow_list)
    assert eng.classify("hint")[0] == OTHER
    assert eng.classify("רמז")[0] == HELP_REQUEST


def test_normalization_rules() -> None:
    assert normalize("  לֹא יוֹדֵעַ!!! ") == ["לא", "יודע!"[:-1]]
    assert normalize("IDK???") == ["idk"]
    assert normalize("...") == ["..."]
    assert normalize("תגיד $x+1$ לי") == ["תגיד", "לי"]  # math masked
    assert normalize("ב-2 עזרה") == ["עזרה"]


@pytest.mark.parametrize(
    ("text", "expect"),
    [
        ("בעזרה", HELP_REQUEST),  # Hebrew prefix tolerance
        ("HINT", HELP_REQUEST),
        ("ממש לא יודעת", NEGATIVE_REPLY),
        ("so idk", NEGATIVE_REPLY),
        ("idk lol so really", OTHER),  # three fillers: too many
        ("i need help with the second step of this exercise please", OTHER),  # over 8 tokens
        ("אני לא מבין למה צריך לחלק", OTHER),
        ("   ", OTHER),
        ("5", ANSWER_ATTEMPT),
        ("3/4", ANSWER_ATTEMPT),
    ],
)
def test_more_classifications(engine: SignalEngine, text: str, expect: str) -> None:
    assert engine.classify(text)[0] == expect


# ---- counters ---------------------------------------------------------------------------------------------------------------
def test_wrong_streak_counts_repeats_resets_on_correct_and_new_step(engine: SignalEngine) -> None:
    s = TutorState()
    r = engine.on_text(s, "$x=5$", ["7"])
    assert (r.turn_class, r.correct) == (ANSWER_ATTEMPT, False)
    engine.on_text(s, "$x=5$", ["7"])  # the same wrong answer counts again
    assert _signals(s) == [("wrong_streak", 1), ("wrong_streak", 2)]
    assert engine.to_rung_2_triggers(s) == ["wrong_streak"]
    engine.on_text(s, "למה מחלקים?", ["7"])  # `other`: no signal, no change
    engine.on_text(s, "זה לא ברור", ["7"])
    assert s.signals.wrong_streak == 2 and len(_signals(s)) == 2
    r = engine.on_text(s, "7", ["7"])
    assert r.correct is True and not r.unaided_correct  # after two wrong answers it is not unaided
    assert s.signals.wrong_streak == 0
    engine.on_text(s, "4", ["7"])
    engine.new_step(s)
    assert s.signals.wrong_streak == 0


def test_equivalent_forms_are_correct(engine: SignalEngine) -> None:
    for answer in ("0.5", "1/2", "2/4", "$x = 1/2$"):
        assert engine.on_text(TutorState(), answer, ["1/2"]).correct is True


def test_unaided_correct_step_and_negative_reply_reset(engine: SignalEngine) -> None:
    s = TutorState()
    engine.on_text(s, "idk", ["7"])
    assert s.signals.negative_reply == 1
    r = engine.on_text(s, "7", ["7"])
    assert r.correct and not r.unaided_correct  # aided: a negative_reply since the step was posed
    assert s.signals.negative_reply == 1  # an aided step does not reset the per-problem counter
    engine.new_step(s)
    r = engine.on_text(s, "7", ["7"])
    assert r.unaided_correct and s.signals.negative_reply == 0  # reset by an unaided correct step


def test_negative_reply_twice_and_repeated_help_request(engine: SignalEngine) -> None:
    s = TutorState()
    engine.on_text(s, "לא יודע", ["7"])
    assert engine.to_rung_2_triggers(s) == []
    engine.on_text(s, "whatever", ["7"])
    assert engine.to_rung_2_triggers(s) == ["negative_reply"]
    t = TutorState()
    engine.on_text(t, "רמז", ["7"])
    assert not engine.repeated_help_request(t)
    assert engine.to_rung_2_triggers(t) == []  # the first help_request at rung 1 gets a smaller question
    assert engine.to_rung_2_triggers(t, socratic_exchanges=1) == ["help_request"]
    engine.on_text(t, "just tell me", ["7"])
    assert engine.repeated_help_request(t) and _signals(t) == [("help_request", 1), ("help_request", 2)]


def test_new_problem_resets_counters(engine: SignalEngine) -> None:
    s = TutorState()
    engine.on_text(s, "רמז", ["7"])
    engine.on_text(s, "4", ["7"])
    engine.new_problem(s)
    assert (s.signals.wrong_streak, s.signals.help_request) == (0, 0)


def test_artifact_answer_counts_like_a_typed_answer(engine: SignalEngine) -> None:
    s = TutorState()
    engine.on_artifact_answer(s, False)
    engine.on_artifact_answer(s, False)
    assert _signals(s) == [("wrong_streak", 1), ("wrong_streak", 2)]
    engine.on_artifact_answer(s, True)
    assert s.signals.wrong_streak == 0 and len(_signals(s)) == 2


# ---- long_pause -------------------------------------------------------------------------------------------------------------
def test_long_pause_registers_once_at_the_configured_seconds(engine: SignalEngine) -> None:
    s = TutorState()
    assert not engine.on_idle(s, 89)
    assert engine.on_idle(s, 90)
    assert not engine.on_idle(s, 200)  # once per pause
    assert _signals(s) == [("long_pause", 1)]
    engine.on_text(s, "7", ["7"])  # a sent message ends the pause
    assert engine.on_idle(s, 95) and _signals(s)[-1] == ("long_pause", 2)


def test_long_pause_suspension_and_missing_heartbeat(engine: SignalEngine, cur: Curriculum) -> None:
    s = TutorState()
    for reason in cur.ladder["long_pause_rules"]["suspended_while"]:
        assert not engine.on_idle(s, 500, [reason])
    assert not engine.on_idle(s, None)  # a throttled tab never creates a pause (AC-05.4)
    assert s.signals.long_pause == 0 and not s.events


def test_long_pause_needs_another_signal_for_rung_two(engine: SignalEngine) -> None:
    s = TutorState()
    engine.on_idle(s, 100)
    assert engine.to_rung_2_triggers(s) == []  # a pause alone changes nothing
    engine.on_text(s, "4", ["7"])  # a wrong answer ends the pause and counts as wrong_streak 1
    assert engine.to_rung_2_triggers(s) == ["long_pause"]
    t = TutorState()
    engine.on_idle(t, 100)
    engine.on_text(t, "7", ["7"])  # correct: no other signal
    assert engine.to_rung_2_triggers(t) == []


# ---- privacy ----------------------------------------------------------------------------------------------------------------
def test_text_is_discarded_and_only_ids_and_counters_are_logged(engine: SignalEngine) -> None:
    s = TutorState()
    secret = "SECRETSTUDENTTEXT"
    for text in (f"idk {secret}", f"hint {secret}", f"$x={secret}$", f"{secret} 9 is wrong"):
        res = engine.on_text(s, text, ["7"])
        assert secret not in repr(res)
    blob = repr(s)
    assert secret not in blob and secret.lower() not in blob
    for e in s.events:
        assert set(e) <= {"event", "signal_id", "counter_value"}


def test_simple_checker_is_not_the_llm() -> None:
    chk = SimpleAnswerChecker()
    assert chk.check("למה מחלקים ב-2?", ["2"]).parsed is False
    assert chk.check("", ["2"]).parsed is False
    assert chk.check("$$7$$", ["7"]).correct
    assert chk.check("$ $", ["7"]).parsed is False
    assert chk.check("x > -3", ["x>-3"]).correct
