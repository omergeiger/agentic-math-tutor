"""Slice 12 QA gate (cycle 33): number-line template, independent of app/backend/tests/test_number_line.py.

Oracles here are written from the spec (docs/artifacts/number-line.md "Slice 12 spec") and the bank's `answer.canonical`, not from the
app code. Drives the real HTTP API on the mock provider. Synthetic personas and sentinel strings only (minors-privacy rule 8).
"""

from __future__ import annotations

import itertools
import json
import logging
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.tutor.mastery import mastery_state
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
CFG = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
FE_I18N = ROOT / "app" / "frontend" / "src" / "i18n"
SK = "alg-8-inequality-1var"
MC = "MC-no-flip-on-negative-multiply"
SENT = "SENTINEL-דנה-0521234567"


def sse(text: str) -> list[tuple[str, Any]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n")
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def parse(canon: str) -> tuple[float, bool, str]:
    m = re.fullmatch(r"x (<=|>=|<|>) (-?\d+(?:\.\d+)?)", canon)
    assert m, canon
    return float(m.group(2)), m.group(1) in ("<=", ">="), "larger" if m.group(1)[0] == ">" else "smaller"


def oracle(sol: tuple[float, bool, str], given: tuple[float, bool, str]) -> str:
    """The spec table written out: wrong boundary -> incorrect; right boundary and both flags right -> correct; else partial."""
    if given[0] != sol[0]:
        return "incorrect"
    return "correct" if given[1:] == sol[1:] else "partial"


def ie_items() -> list[dict[str, Any]]:
    return [
        it
        for it in CUR._bank.values()
        if (it.get("artifact") or {}).get("template") == "number-line" and it["artifact"]["params"]["mode"] == "mark_solution"
    ]


def sess(c: TestClient, sid: str) -> Any:
    return c.app.state.store.get(sid)  # type: ignore[attr-defined]


def inject(c: TestClient, sid: str, item_id: str, lang: str = "en", rung: int = 1) -> str:
    from amt.artifacts import number_line as nl

    art = nl.build(CUR.item(item_id), lang, rung, mode="mark_solution")
    sess(c, sid).add_artifact(art)
    return art.artifact_id


def post(c: TestClient, sid: str, aid: str, **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": body.pop("kind", "answer_submitted"), **body})


def cat_and_ctx() -> tuple[Any, Any]:
    from amt.teacher.view_model import ViewCatalog, ViewContext

    names = yaml.safe_load((CFG.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    return ViewCatalog.from_curriculum(CUR, names), ViewContext("P05", 8, "standard", "en", True)


# ---- 1. answer-check table, over HTTP, for every number-line item in the bank -------------------------------------------------
def test_bank_has_the_number_line_items() -> None:
    ids = {i["id"] for i in ie_items()}
    assert {"prob-ie-01", "prob-ie-02", "prob-ie-03", "prob-ie-04"} <= ids


@pytest.mark.parametrize("item_id", sorted(i["id"] for i in ie_items()))
def test_grading_table_over_http_and_mc_only_for_common_error_triples(item_id: str) -> None:
    item = CUR.item(item_id)
    sol = parse(item["answer"]["canonical"])
    ce = {
        parse(e["wrong_answer"]): e["mc_id"]
        for e in item.get("common_errors") or []
        if re.fullmatch(r"x (<=|>=|<|>) -?\d+(\.\d+)?", e["wrong_answer"])
    }
    wrong_b = sol[0] + 2
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        for b_ok, c_ok, d_ok in itertools.product([True, False], repeat=3):
            aid = inject(c, sid, item_id)
            given = (
                sol[0] if b_ok else wrong_b,
                sol[1] if c_ok else not sol[1],
                sol[2] if d_ok else ("smaller" if sol[2] == "larger" else "larger"),
            )
            r = post(c, sid, aid, boundary=given[0], closed=given[1], direction=given[2])
            assert r.status_code == 200
            assert r.json() == {"result": oracle(sol, given)}, (item_id, given)
            ev = [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"][-1]
            assert ev["result"] == oracle(sol, given)
            expect_mc = ce.get(given) if oracle(sol, given) != "correct" else None
            assert ev["mc_id"] == expect_mc, (item_id, given)
            assert "MC-" not in r.text
        blob = json.dumps([e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"])
        assert "boundary" not in blob and "direction" not in blob and '"closed"' not in blob


def test_spec_examples_and_prob_ie_02_mc() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-01")  # x > 3
        assert post(c, sid, a, boundary=3, closed=False, direction="smaller").json() == {"result": "partial"}
        assert post(c, sid, a, boundary=3, closed=True, direction="larger").json() == {"result": "partial"}
        assert post(c, sid, a, boundary=3, closed=True, direction="smaller").json() == {"result": "partial"}
        assert post(c, sid, a, boundary=2, closed=False, direction="larger").json() == {"result": "incorrect"}
        assert post(c, sid, a, boundary=3, closed=False, direction="larger").json() == {"result": "correct"}
        ev = [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"]
        assert [e["mc_id"] for e in ev] == [None] * 5
        assert [e["attempt_n"] for e in ev] == [1, 2, 3, 4, 5]
        assert post(c, sid, a, boundary=3, closed=False, direction="larger").status_code == 422  # locked
        b = inject(c, sid, "prob-ie-02")
        assert post(c, sid, b, boundary=-3, closed=False, direction="larger").json() == {"result": "partial"}
        assert [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"][-1]["mc_id"] == MC
        d = inject(c, sid, "prob-ie-03")
        post(c, sid, d, boundary=-4, closed=True, direction="larger")
        assert [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"][-1]["mc_id"] == MC


@pytest.mark.parametrize(
    "body",
    [
        {"boundary": True, "closed": True, "direction": "larger"},
        {"boundary": "3", "closed": True, "direction": "larger"},
        {"boundary": 3, "closed": 1, "direction": "larger"},
        {"boundary": 3, "closed": "yes", "direction": "larger"},
        {"boundary": 3, "closed": True, "direction": "left"},
        {"boundary": 999, "closed": True, "direction": "larger"},
        {"boundary": 3, "closed": True},
        {"closed": True, "direction": "larger"},
        {"boundary": 3, "closed": True, "direction": "larger", "extra": SENT},
    ],
)
def test_malformed_answers_refused_without_echo(body: dict[str, Any]) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-01")
        r = post(c, sid, a, **body)
        assert r.status_code in (422, 400)
        assert SENT not in r.text
        assert not [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"]


def test_boundary_outside_the_item_range_is_refused() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-01")  # range [-6, 6]
        assert post(c, sid, a, boundary=7, closed=False, direction="larger").status_code == 422


# ---- 2. no solution to the client before rung 4 ------------------------------------------------------------------------------
@pytest.mark.parametrize("lang", ["he", "en"])
def test_p05_stream_leaks_nothing_before_rung_4_and_shows_solution_only_at_rung_4(lang: str) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": lang}).json()["session_id"]
        modes: list[tuple[int, str, int]] = []
        for turn in range(1, 10):
            r = c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": lang})
            assert r.status_code == 200
            rung = sess(c, sid).tutor.rung
            for name, d in sse(r.text):
                if name != "artifact" or d["template_id"] != "number-line":
                    continue
                modes.append((turn, d["mode"], rung))
                if d["mode"] == "mark_solution":
                    assert set(d) == {"artifact_id", "template_id", "schema_version", "mode", "range", "step", "variable"}
        assert any(m == "mark_solution" for _, m, _ in modes)
        sol = [(t, r) for t, m, r in modes if m == "show_solution"]
        assert len(sol) == 1 and sol[0][1] == 4, modes
        assert all(r in (1, 2, 3) for _, m, r in modes if m == "mark_solution")


def test_mark_solution_answers_never_return_the_solution_and_show_solution_is_refused_at_rungs_1_to_3() -> None:
    from amt.artifacts import number_line as nl
    from amt.artifacts.registry import ArtifactError

    for rung in (1, 2, 3):
        with pytest.raises(ArtifactError):
            nl.build(CUR.item("prob-ie-02"), "en", rung, mode="show_solution")
    art = nl.build(CUR.item("prob-ie-02"), "en", 4, mode="show_solution")
    assert art.render()["shown"] == {"boundary": -3, "closed": False, "direction": "smaller"}
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-02")
        for g in ([-3, False, "larger"], [2, True, "smaller"], [-3, False, "smaller"]):
            r = post(c, sid, a, boundary=g[0], closed=g[1], direction=g[2])
            assert set(r.json()) == {"result"}
            assert r.headers["cache-control"] == "no-store"
        sess(c, sid).add_artifact(art)
        assert post(c, sid, art.artifact_id, boundary=-3, closed=False, direction="smaller").status_code == 422


# ---- 3. neutral feedback -----------------------------------------------------------------------------------------------------
BAN_EN = re.compile(r"flip|revers|opposite|switch|wrong way|direction|sign|negative|smaller|larger|left|to the right|-3|x\s*[<>]", re.I)
BAN_HE = re.compile("הפו|היפו|להפוך|הפיכ|כיוון|סימן|שלילי|שמאל|ימינ|קטן|גדול|-3")


def test_feedback_strings_are_neutral_and_exist_in_both_languages() -> None:
    he = json.loads((FE_I18N / "he.json").read_text(encoding="utf-8"))
    en = json.loads((FE_I18N / "en.json").read_text(encoding="utf-8"))
    meta = json.loads((FE_I18N / "strings.meta.json").read_text(encoding="utf-8"))
    nl_keys = sorted(k for k in en if k.startswith("nl."))
    assert nl_keys == sorted(k for k in he if k.startswith("nl."))
    for k in ("nl.feedbackCorrect", "nl.feedbackPartial", "nl.feedbackIncorrect"):
        assert not BAN_EN.search(en[k]), (k, en[k])
        assert not BAN_HE.search(he[k]), (k, he[k])
    assert "!" not in "".join(en[k] + he[k] for k in nl_keys)
    flat = json.dumps(meta)
    for k in nl_keys:
        assert k in flat
    assert "שמאל" not in he["nl.dirSmaller"] + he["nl.dirLarger"] and "ימין" not in he["nl.dirSmaller"] + he["nl.dirLarger"]


def test_template_response_bodies_carry_no_hint() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "he"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-02", "he")
        r = post(c, sid, a, boundary=-3, closed=False, direction="larger")
        assert r.json() == {"result": "partial"} and len(r.text) < 40


# ---- 4. mastery precedence and the not_secured invariant ----------------------------------------------------------------------
M = CUR.ladder["mastery"]


@pytest.mark.parametrize(
    "outcomes,ns,expected",
    [
        ([], True, "not_secured"),
        ([], False, "new"),
        (["solved_alone", "solved_alone"], True, "not_secured"),
        (["shown_solution", "shown_solution"], True, "not_secured"),
        (["shown_solution"], False, "struggling"),
        (["solved_guided", "shown_solution"], False, "struggling"),
        (["solved_guided", "solved_guided"], False, "in_progress"),
        (["solved_alone", "solved_alone"], False, "mastered"),
        (["solved_alone"], False, "in_progress"),
        (["shown_solution", "solved_alone", "solved_alone"], False, "in_progress"),
        (["shown_solution", "shown_solution", "solved_guided", "solved_guided"], False, "struggling"),
    ],
)
def test_mastery_precedence(outcomes: list[str], ns: bool, expected: str) -> None:
    assert mastery_state(outcomes, ns, M) == expected


def test_mastery_exhaustive_struggling_and_mastered_exclusive() -> None:
    for n in (1, 2, 3, 4):
        for outs in itertools.product(["solved_alone", "solved_guided", "shown_solution"], repeat=n):
            win = outs[-3:]
            mean = sum(M["scores"][o] for o in win) / len(win)
            got = mastery_state(list(outs), False, M)
            if mean <= M["struggling_at"]:
                assert got == "struggling", (outs, got)
            elif mean >= M["mastered_at"] and n >= M["min_problems_for_mastered"]:
                assert got == "mastered", (outs, got)
            else:
                assert got == "in_progress", (outs, got)


def test_not_secured_invariant_in_the_view_for_every_role() -> None:
    from amt.teacher.view_model import build_teacher_view

    cat, ctx = cat_and_ctx()
    start = {"event": "problem_started", "skill_id": SK, "grade": 8, "track": "standard", "problem_seq": 1}
    for role, ns in itertools.product(["main", "check", "stepping_stone"], [True, False]):
        ev = [dict(start), {"event": "problem_closed", "outcome": "shown_solution", "role": role, "skill_not_secured": ns}]
        v = build_teacher_view(ev, ctx, cat, "en")
        assert v["summary"], (role, ns)
        for row in v["summary"]:
            assert row["not_secured"] == (row["mastery"] == {"s": "masteryNotSecured"}), (role, ns, row)


def test_cap_lifts_only_by_a_later_main_solved_alone() -> None:
    from amt.teacher.view_model import build_teacher_view

    cat, ctx = cat_and_ctx()

    def state(*closes: tuple[str, str, bool]) -> Any:
        ev: list[dict[str, Any]] = []
        for role, out, ns in closes:
            ev += [
                {"event": "problem_started", "skill_id": SK, "grade": 8, "track": "standard", "problem_seq": 1},
                {"event": "problem_closed", "outcome": out, "role": role, "skill_not_secured": ns},
            ]
        return build_teacher_view(ev, ctx, cat, "en")["summary"][0]

    assert state(("main", "shown_solution", True))["not_secured"]
    assert state(("main", "shown_solution", True), ("main", "solved_guided", False))["not_secured"]
    assert state(("main", "shown_solution", True), ("check", "solved_alone", False))["not_secured"]
    assert not state(("main", "shown_solution", True), ("main", "solved_alone", False))["not_secured"]


# ---- 5. check_question partial/none rows -------------------------------------------------------------------------------------
def test_check_question_rows_for_every_result_and_unknown_result_raises_content_free() -> None:
    from amt.teacher.view_model import build_teacher_view

    cat, ctx = cat_and_ctx()
    start = {"event": "problem_started", "skill_id": SK, "grade": 8, "track": "standard", "problem_seq": 1}
    for result, key in (
        ("pass", "resultPass"),
        ("correct", "resultPass"),
        ("fail", "resultFail"),
        ("incorrect", "resultFail"),
        ("partial", "resultPartial"),
        ("none", "resultNotFinished"),
    ):
        ev = [start, {"event": "check_question", "result": result, "attempt_number": 2, "level": "easier"}]
        rows = [r for r in build_teacher_view(ev, ctx, cat, "en")["path"] if r["type"] == "check_question"]
        assert len(rows) == 1 and key in json.dumps(rows[0]), (result, rows)
    ev = [
        start,
        {"event": "check_question", "result": "partial", "attempt_number": 1, "level": "easier"},
        {"event": "check_question", "result": "none", "attempt_number": 1, "level": "easier"},
        {"event": "check_question", "result": "fail", "attempt_number": 1, "level": "easier"},
    ]
    rows = [r for r in build_teacher_view(ev, ctx, cat, "en")["path"] if r["type"] == "check_question"]
    assert len(rows) == 3
    with pytest.raises(ValueError) as ei:
        build_teacher_view([start, {"event": "check_question", "result": SENT, "attempt_number": 1, "level": "easier"}], ctx, cat, "en")
    assert SENT not in str(ei.value)


def test_unmapped_stone_outcome_is_an_error_and_unresolved_is_shown() -> None:
    from amt.teacher.view_model import build_teacher_view

    cat, ctx = cat_and_ctx()
    base = {"event": "stepping_stone", "used": True, "reason_code": "step_failing"}
    v = build_teacher_view([{**base, "outcome": "unresolved"}], ctx, cat, "en")
    assert "outcomeUnresolved" in json.dumps(v["path"])
    with pytest.raises(ValueError):
        build_teacher_view([{**base, "outcome": "bogus"}], ctx, cat, "en")


def test_teacher_strings_new_keys_in_both_languages() -> None:
    he = json.loads((FE_I18N / "he.json").read_text(encoding="utf-8"))
    en = json.loads((FE_I18N / "en.json").read_text(encoding="utf-8"))
    assert he["outcomeUnresolved"] == "לא נפתרה" and en["outcomeUnresolved"] == "Not solved"
    assert he["resultPartial"] and en["resultPartial"] and he["resultNotFinished"] and en["resultNotFinished"]


# ---- 6. privacy: nothing content-like in logs --------------------------------------------------------------------------------
def test_logs_carry_no_answer_values_text_or_ids_through_a_p05_number_line_run(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger().setLevel(logging.DEBUG)
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "he"}).json()["session_id"]
        aid = None
        for _ in range(2):
            r = c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": "he"})
            for n, d in sse(r.text):
                if n == "artifact" and d["template_id"] == "number-line":
                    aid = d["artifact_id"]
        assert aid
        assert post(c, sid, aid, boundary=-3, closed=False, direction="larger").json() == {"result": "partial"}
        assert post(c, sid, aid, boundary=-3, closed=False, direction="smaller").json() == {"result": "correct"}
        post(c, sid, aid, kind="reset")
        c.post(f"/api/sessions/{sid}/end")
    recs = [r for r in caplog.records if r.name.split(".")[0] not in ("httpx", "httpcore", "asyncio")]  # client-side URL logging is the test harness
    assert recs
    msgs = "\n".join(r.getMessage() for r in recs)
    text = msgs + "\n".join(str(r.__dict__) for r in recs)
    for bad in (SENT, "0521234567", sid, aid, MC, "-3", "x <", "x >", "boundary", "direction", "solution"):
        assert bad not in text, bad
    assert not re.search("[֐-׿]", msgs)


def test_reset_records_no_attempt_and_no_signal() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-02")
        assert post(c, sid, a, kind="reset").json() == {"result": "reset"}
        ev = sess(c, sid).tutor.events
        rows = [(e["kind"], e["result"], e["attempt_n"]) for e in ev if e["event"] == "artifact_event"]
        assert rows == [("reset", "none", 0)]
        assert not [e for e in ev if e["event"] == "signal"]


# ---- 7. P05 scripted run through the number line ---------------------------------------------------------------------------
@pytest.mark.parametrize("lang", ["he", "en"])
def test_p05_scripted_run_with_marks_teacher_view_and_ladder(lang: str) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": lang}).json()["session_id"]
        for turn in range(1, 10):
            r = c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": lang})
            parts = sse(r.text)
            assert not [n for n, _ in parts if n in ("artifact_failed", "error")]
            if turn == 1:
                first = next(d for n, d in parts if n == "artifact")
                for _ in range(2):  # repeated partial: x > -3 twice
                    got = post(c, sid, first["artifact_id"], boundary=-3, closed=False, direction="larger").json()
                    assert got == {"result": "partial"}
        ev = sess(c, sid).tutor.events
        art_ev = [e for e in ev if e["event"] == "artifact_event"]
        assert [(e["result"], e["mc_id"]) for e in art_ev] == [("partial", MC), ("partial", MC)]
        trans = [(e["from"], e["to"]) for e in ev if e["event"] == "rung_transition"]
        assert (1, 4) not in trans and (2, 4) in trans
        v = c.get(f"/api/sessions/{sid}/teacher-view", params={"lang": lang}).json()
        blob = json.dumps(v, ensure_ascii=False)
        assert SENT not in blob and sid not in blob and "boundary" not in blob
        types = [x["type"] for x in v["path"]]
        assert "misconception" in types and "escalation" in types
        assert [m["id"] for m in v["misconceptions"]] == [MC]


@pytest.mark.parametrize("lang", ["he", "en"])
def test_p05_repeated_partial_never_builds_wrong_streak_and_other_signals_still_register(lang: str) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": lang}).json()["session_id"]
        # free try starts in the lobby, where no counter exists (matcher spec R-3): open a problem so help and negative replies count
        c.post(f"/api/sessions/{sid}/turns", json={"text": "3x + 2 > 11", "lang": lang})
        a = inject(c, sid, "prob-ie-02", lang)
        for _ in range(5):
            assert post(c, sid, a, boundary=-3, closed=False, direction="larger").json() == {"result": "partial"}
        ev = sess(c, sid).tutor.events
        assert not [e for e in ev if e["event"] == "signal" and e["signal_id"] == "wrong_streak"]
        assert sess(c, sid).tutor.signals.wrong_streak == 0
        c.post(f"/api/sessions/{sid}/turns", json={"text": "לא יודע" if lang == "he" else "idk lol", "lang": lang})
        c.post(f"/api/sessions/{sid}/turns", json={"text": "תגיד לי את התשובה" if lang == "he" else "just tell me", "lang": lang})
        sig = [(e["signal_id"], e["counter_value"]) for e in sess(c, sid).tutor.events if e["event"] == "signal"]
        assert ("negative_reply", 1) in sig and ("help_request", 1) in sig, sig


# D-S12-01 (fixed in cycle 35): every submitted artifact answer, partial included, ends the pause.
def test_long_pause_registers_again_after_a_partial_answer() -> None:
    """Pause, partial answer, pause: the second pause must register (an answer ends the pause)."""
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        a = inject(c, sid, "prob-ie-02")
        c.post(f"/api/sessions/{sid}/turns", json={"trigger": "idle", "lang": "en"})
        post(c, sid, a, boundary=-3, closed=False, direction="larger")
        c.post(f"/api/sessions/{sid}/turns", json={"trigger": "idle", "lang": "en"})
        lp = [e["counter_value"] for e in sess(c, sid).tutor.events if e["event"] == "signal" and e["signal_id"] == "long_pause"]
        assert lp == [1, 2], lp
