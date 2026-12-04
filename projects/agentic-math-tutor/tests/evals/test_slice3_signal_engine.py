"""Slice 3 gate: independent QA tests of the student-text signal engine (D-S2-09), D-S2-14 trigger ids, v0.6 log conventions.

Independent of app/backend/tests/test_signals.py: the expected classes come from the config file's test_vectors and from QA's own
oracles below; persona-level checks drive the real HTTP API on the mock provider. Synthetic sentinels only (minors-privacy rule 8).
"""

from __future__ import annotations

import io
import json
import logging
import re
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

import pytest
import yaml
from amt.config import load_config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.tutor import signals as signals_mod
from amt.tutor.events import EventError, make_event
from amt.tutor.signals import SignalEngine, SignalRules
from amt.tutor.state import TutorState
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
CUR_DIR = ROOT / "curriculum" / "v0.6"
LADDER: dict[str, Any] = yaml.safe_load(
    (CUR_DIR / "ladder-config.yaml").read_text(encoding="utf-8")
)
PERSONAS: list[dict[str, Any]] = yaml.safe_load(
    (CUR_DIR / "personas.yaml").read_text(encoding="utf-8")
)["personas"]
SENTINEL = "SENTINEL-דנה-כהן-0521234567-dana@example.test"
VECTORS = LADDER["student_text_signals"]["test_vectors"]


@pytest.fixture(scope="module")
def cur() -> Curriculum:
    return Curriculum(ROOT / "curriculum", "0.6")


def _engine(cur: Curriculum, track: str = "") -> SignalEngine:
    return SignalEngine(SignalRules(cur.ladder, track), cur.event_allow_list)


def _sig(st: TutorState) -> list[tuple[str, int]]:
    return [
        (e["signal_id"], e["counter_value"])
        for e in st.events
        if e["event"] == "signal"
    ]


# ---- 1. the 17 vectors -------------------------------------------------------------------------------------------------------
def test_there_are_17_vectors_and_each_classifies_as_the_config_says(
    cur: Curriculum,
) -> None:
    assert len(VECTORS) == 17
    eng = _engine(cur)
    for v in VECTORS:
        got, _ = eng.classify(v["text"], ["7"])
        assert got == v["expect"], (v["text"], got, v["expect"])


def test_vectors_through_on_text_set_the_right_counter_and_nothing_else(
    cur: Curriculum,
) -> None:
    for v in VECTORS:
        st = TutorState()
        _engine(cur).on_text(st, v["text"], ["7"])
        ids = [s for s, _ in _sig(st)]
        want = {
            "negative_reply": ["negative_reply"],
            "help_request": ["help_request"],
            "other": [],
            "answer_attempt": ["wrong_streak"],
        }
        # "$x = 7$" and the hedge "אולי 7?" are answer attempts against expected ["7"]: x=7 is correct (no signal); the hedge is correct too
        if v["expect"] == "answer_attempt":
            assert ids == [], (v["text"], ids)
        else:
            assert ids == want[v["expect"]], (v["text"], ids)


@pytest.mark.parametrize(
    ("text", "expect"),
    [
        ("לֹא יוֹדֵעַ", "negative_reply"),  # niqqud
        ("IDK LOL", "negative_reply"),  # case
        ("ולא יודע", "negative_reply"),  # prefix on the first cue token
        ("לא יודע בכלל איך להתחיל פה", "other"),  # entry inside a long message
        ("רמז בבקשה", "help_request"),
        (
            "הרמז הזה לא עוזר לי בכלל ואני לא מבין למה זה כך",
            "other",
        ),  # cue but > 8 tokens
        ("מה זה אגפים?", "other"),
        ("   ", "other"),
        ("hint??!!", "help_request"),
        ("$$x=7$$", "answer_attempt"),
        ("7", "answer_attempt"),
        ("-3", "answer_attempt"),
        ("יש לי שאלה", "other"),
    ],
)
def test_extra_edge_classifications(cur: Curriculum, text: str, expect: str) -> None:
    got, _ = _engine(cur).classify(text, ["7"])
    assert got == expect, (text, got)


def test_wrong_streak_and_negative_reply_counting(cur: Curriculum) -> None:
    eng, st = _engine(cur), TutorState()
    eng.on_text(st, "8", ["7"])
    eng.on_text(st, "8", ["7"])  # repeated identical wrong counts
    assert _sig(st) == [("wrong_streak", 1), ("wrong_streak", 2)]
    assert eng.to_rung_2_triggers(st) == ["wrong_streak"]
    eng.on_text(st, "7", ["7"])
    assert st.signals.wrong_streak == 0
    st2 = TutorState()
    eng.on_text(st2, "לא יודע", [])
    assert eng.to_rung_2_triggers(st2) == []
    eng.on_text(st2, "idk", [])
    assert eng.to_rung_2_triggers(st2) == ["negative_reply"]
    assert not eng.repeated_help_request(st2)


def test_help_request_needs_a_socratic_exchange_for_rung_2_and_second_is_repeated(
    cur: Curriculum,
) -> None:
    eng, st = _engine(cur), TutorState()
    eng.on_text(st, "רמז", [])
    assert (
        eng.to_rung_2_triggers(st, socratic_exchanges=0) == []
    )  # first help at rung 1 before a Socratic exchange: smaller question
    assert not eng.repeated_help_request(st)
    eng.on_text(st, "hint", [])
    assert eng.repeated_help_request(st)


def test_equivalent_answer_forms_are_correct_not_wrong(cur: Curriculum) -> None:
    eng = _engine(cur)
    for txt, exp in [
        ("0.5", ["1/2"]),
        ("2/4", ["1/2"]),
        ("x=7", ["7"]),
        ("$x = 7$", ["7"]),
    ]:
        st = TutorState()
        eng.on_text(st, txt, exp)
        assert _sig(st) == [], (txt, _sig(st))


def test_unparseable_text_is_other_never_wrong(cur: Curriculum) -> None:
    st = TutorState()
    _engine(cur).on_text(st, "אני חושבת שצריך לחלק את שני האגפים", ["7"])
    assert _sig(st) == [] and st.signals.wrong_streak == 0


def test_long_pause_once_per_pause_suspension_and_other_signal_rule(
    cur: Curriculum,
) -> None:
    eng, st = _engine(cur), TutorState()
    limit = SignalRules(cur.ladder, "").long_pause_s
    assert not eng.on_idle(st, None) and not eng.on_idle(st, limit - 1)
    assert eng.on_idle(st, limit) and not eng.on_idle(st, limit * 3)  # once per pause
    assert eng.to_rung_2_triggers(st) == []  # a pause alone never escalates
    eng.on_text(
        st, "8", ["7"]
    )  # wrong answer = other signal on the step; the message also ends the pause
    assert "long_pause" in eng.to_rung_2_triggers(st)
    st2 = TutorState()
    suspended = next(iter(SignalRules(cur.ladder, "").suspended_while))
    assert not eng.on_idle(st2, limit, {suspended})


def test_new_problem_resets_every_counter(cur: Curriculum) -> None:
    eng, st = _engine(cur), TutorState()
    eng.on_text(st, "8", ["7"])
    eng.on_text(st, "hint", [])
    eng.on_text(st, "idk", [])
    eng.new_problem(st)
    s = st.signals
    assert (s.wrong_streak, s.help_request, s.negative_reply, s.long_pause) == (
        0,
        0,
        0,
        0,
    )


def test_artifact_wrong_answer_counts_and_resets_pause(cur: Curriculum) -> None:
    eng, st = _engine(cur), TutorState()
    eng.on_idle(st, 10**6)
    eng.on_artifact_answer(st, False)
    eng.on_artifact_answer(st, False)
    assert st.signals.wrong_streak == 2 and not st.signals.pause_registered
    eng.on_artifact_answer(st, True)
    assert st.signals.wrong_streak == 0


def test_tracks_change_the_wrong_streak_limit_only_through_config(
    cur: Curriculum,
) -> None:
    for name, t in (cur.ladder.get("tracks") or {}).items():
        want = int(t.get("wrong_streak") or cur.ladder["default"]["wrong_streak"])
        assert SignalRules(cur.ladder, name).wrong_streak_limit == want


# ---- 2. privacy ------------------------------------------------------------------------------------------------------------
def test_no_student_text_survives_in_state_events_logs_or_output(
    cur: Curriculum, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    eng, st = _engine(cur), TutorState()
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        for t in (
            SENTINEL,
            f"{SENTINEL} idk",
            f"רמז {SENTINEL}",
            f"{SENTINEL} 8",
            f"$x={SENTINEL}$",
            "idk",
            "hint",
            "9",
        ):
            res = eng.on_text(st, t, ["7"])
            assert SENTINEL not in repr(res)
    blob = (
        json.dumps(st.events, ensure_ascii=False)
        + repr(st)
        + out.getvalue()
        + err.getvalue()
        + caplog.text
    )
    assert (
        SENTINEL not in blob
        and "SENTINEL" not in blob
        and "0521234567" not in blob
        and "dana@" not in blob
    )
    for e in st.events:
        assert set(e) == {"event", "signal_id", "counter_value"}
        assert e["signal_id"] in {
            "wrong_streak",
            "help_request",
            "negative_reply",
            "long_pause",
        } and isinstance(e["counter_value"], int)


def test_signal_module_has_no_logging_print_or_storage() -> None:
    src = Path(signals_mod.__file__).read_text(encoding="utf-8")
    assert not re.search(
        r"\b(logging|logger|print\(|open\(|write_text|sqlite|pickle|json\.dump)", src
    )
    # cues are data: no Hebrew cue literal in code (only the niqqud/prefix character classes)
    assert not re.search(r"[\"'][^\"']*(יודע|תגיד|רמז)[^\"']*[\"']", src)


def test_signal_event_refuses_free_text_in_either_field(cur: Curriculum) -> None:
    allow = cur.event_allow_list
    for bad in (
        {"signal_id": "אני לא מבין", "counter_value": 1},
        {"signal_id": "wrong_streak", "counter_value": SENTINEL},
        {"signal_id": "wrong_streak", "counter_value": 1, "text": "x"},
    ):
        with pytest.raises(EventError):
            make_event(allow, "signal", bad)


# ---- 3. trigger-id validation (D-S2-14) -----------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "bad",
    [
        [],
        None,
        "wrong_streak",
        ["WRONG_STREAK"],
        ["wrong_streak", "followup_fail"],
        ["followup_fail", "full_solution_shown"],
        [""],
        [7],
        ["a b"],
    ],
)
def test_invalid_triggers_are_rejected(cur: Curriculum, bad: Any) -> None:
    with pytest.raises(EventError) as ei:
        make_event(
            cur.event_allow_list,
            "rung_transition",
            {"from": 1, "to": 2, "trigger_signal_ids": bad},
            cur.transition_reasons,
        )
    assert "WRONG_STREAK" not in str(ei.value) and "a b" not in str(
        ei.value
    )  # never echoes the value


def test_every_valid_reason_is_accepted(cur: Curriculum) -> None:
    for r in [
        *LADDER["transition_reasons"]["student_signal"],
        *LADDER["transition_reasons"]["engine_derived"],
    ]:
        make_event(
            cur.event_allow_list,
            "rung_transition",
            {"from": 2, "to": 3, "trigger_signal_ids": [r]},
            cur.transition_reasons,
        )


def test_missing_transition_reasons_is_a_load_error(tmp_path: Path) -> None:
    import shutil

    shutil.copytree(ROOT / "curriculum" / "v0.6", tmp_path / "v0.6")
    lad = yaml.safe_load(
        (tmp_path / "v0.6" / "ladder-config.yaml").read_text(encoding="utf-8")
    )
    del lad["transition_reasons"]
    (tmp_path / "v0.6" / "ladder-config.yaml").write_text(
        yaml.safe_dump(lad, allow_unicode=True), encoding="utf-8"
    )
    c = Curriculum(tmp_path, "0.6")
    with pytest.raises(Exception, match="transition_reasons"):
        _ = c.transition_reasons


# ---- 4/5. persona sessions through the real API: v0.6 log conventions, D4/D9 events, ladder safety -----------------------------
def _run(persona: dict[str, Any], lang: str = "he") -> list[dict[str, Any]]:
    app = create_app(load_config({"AMT_MOCK_DELAY_MS": "0"}))
    c = TestClient(app)
    sid = c.post(
        "/api/sessions", json={"persona_id": persona["id"], "lang": lang}
    ).json()["session_id"]
    for t in persona["scenario"]["turns"]:
        idle = t["student"]["kind"] == "idle"
        body: dict[str, Any] = {"text": "" if idle else "x", "lang": lang}
        if idle:
            body["trigger"] = "idle"
        assert c.post(f"/api/sessions/{sid}/turns", json=body).status_code == 200
    return c.get(f"/api/sessions/{sid}/events").json()["events"]  # type: ignore[no-any-return]


@pytest.fixture(scope="module")
def logs() -> dict[str, list[dict[str, Any]]]:
    return {p["id"]: _run(p) for p in PERSONAS}


def test_all_logged_transitions_have_valid_ids_and_closes_have_a_role(
    logs: dict[str, list[dict[str, Any]]],
) -> None:
    valid = {
        *LADDER["transition_reasons"]["student_signal"],
        *LADDER["transition_reasons"]["engine_derived"],
    }
    for pid, ev in logs.items():
        for e in ev:
            if e["event"] == "rung_transition":
                assert (
                    e["trigger_signal_ids"] and set(e["trigger_signal_ids"]) <= valid
                ), (pid, e)
            if e["event"] == "problem_closed":
                assert e["role"] in {"main", "check", "stepping_stone"}, (pid, e)


def test_no_two_to_one_at_a_new_problem_and_no_de_escalation_across_a_boundary(
    logs: dict[str, list[dict[str, Any]]],
) -> None:
    for pid, ev in logs.items():
        for i, e in enumerate(ev):
            if e["event"] == "problem_started" and i:
                nxt = ev[i + 1] if i + 1 < len(ev) else {}
                prev = ev[i - 1]
                for x in (prev, nxt):
                    assert not (
                        x.get("event") == "rung_transition"
                        and x["from"] > x["to"] == 1
                        and x["from"] == 2
                    ), (pid, x)
        # a 2 -> 1 may only ever be unaided_correct_step inside a problem, never beside a boundary
        for i, e in enumerate(ev):
            if e["event"] == "rung_transition" and (e["from"], e["to"]) == (2, 1):
                around = [ev[j]["event"] for j in (i - 1, i + 1) if 0 <= j < len(ev)]
                assert "problem_started" not in around, (pid, around)


def test_full_solution_only_with_rung_four_logged_once_and_followed_by_four_to_three(
    logs: dict[str, list[dict[str, Any]]],
) -> None:
    for pid, ev in logs.items():
        t43 = [
            e
            for e in ev
            if e["event"] == "rung_transition" and (e["from"], e["to"]) == (4, 3)
        ]
        shown = [
            e
            for e in ev
            if e["event"] == "problem_closed" and e.get("outcome") == "shown_solution"
        ]
        assert len(t43) == len(shown), (pid, len(t43), len(shown))
        for e in t43:
            assert e["trigger_signal_ids"] == ["full_solution_shown"]
        entries = [e for e in ev if e["event"] == "rung_transition" and e["to"] == 4]
        for e in entries:
            assert e["from"] == 2 and set(e["trigger_signal_ids"]) <= {
                "wrong_streak",
                "help_request",
                "long_pause",
                "negative_reply",
            }


def test_p05_reaches_rung_four_and_nobody_else_does(
    logs: dict[str, list[dict[str, Any]]],
) -> None:
    reached = {
        pid
        for pid, ev in logs.items()
        if any(e["event"] == "rung_transition" and e["to"] == 4 for e in ev)
    }
    spec = {
        p["id"]
        for p in PERSONAS
        if any(
            e["event"] == "rung_transition" and e.get("fields", {}).get("to") == 4
            for t in p["scenario"]["turns"]
            for e in t.get("expect", [])
        )
    }
    assert reached == spec == {"P05"}


def test_d4_events_in_p07_p08(logs: dict[str, list[dict[str, Any]]]) -> None:
    for pid in ("P07", "P08"):
        names = [e["event"] for e in logs[pid]]
        for n in ("preference_stated", "mode_switch", "worked_example_shown"):
            assert n in names, (pid, n)
        assert (
            names.index("preference_stated")
            < names.index("mode_switch")
            < names.index("worked_example_shown")
        )
    p08 = logs["P08"]
    assert any(
        e["event"] == "followup_result" and e.get("result") == "fail" for e in p08
    )
    assert any(
        e["event"] == "rung_transition"
        and e["trigger_signal_ids"] == ["followup_fail"]
        and (e["from"], e["to"]) == (1, 2)
        for e in p08
    )
    assert any(e["event"] == "mode_return" for e in p08)
    closes = [e for e in p08 if e["event"] == "problem_closed"]
    assert [e["role"] for e in closes] == [
        "check"
    ]  # the guided close of the follow-up is a check, never a main problem
    for pid, ev in logs.items():
        if pid not in ("P07", "P08"):
            assert not any(
                e["event"] in ("mode_switch", "worked_example_shown", "mode_return")
                for e in ev
            ), pid


def test_d9_check_question_logged_and_hint_stone_present(
    logs: dict[str, list[dict[str, Any]]],
) -> None:
    for pid, ev in logs.items():
        closes = [
            e for e in ev if e["event"] == "problem_closed" and e["role"] == "main"
        ]
        if closes:
            assert any(e["event"] == "check_question" for e in ev), pid
    assert any(e["event"] == "stepping_stone" for ev in logs.values() for e in ev)


def test_no_text_in_any_persona_log(logs: dict[str, list[dict[str, Any]]]) -> None:
    tok = re.compile(r"^[A-Za-z0-9_.:-]{0,64}$")
    for pid, ev in logs.items():
        for e in ev:
            for k, v in e.items():
                for item in v if isinstance(v, list) else [v]:
                    assert (
                        isinstance(item, (int, bool)) or item is None or tok.match(item)
                    ), (pid, k, item)
