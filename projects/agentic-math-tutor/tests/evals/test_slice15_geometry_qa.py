"""Slice 15 QA gate: geometry-construction template, independent of app/backend/tests/test_geometry_construction.py.

Oracles come from the spec (docs/artifacts/geometry-construction.md, "First build scope" and the cycle 41 rulings) and the bank, not
from the app's grader. Mock provider only; synthetic data and sentinel strings only (minors-privacy rule 8). Also verifies the
slice 14 fixes D-S14-01 to 04 and the three new developer changes (one hypotenuse, 40 interaction cap, role text tags).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from amt.api import routes
from amt.artifacts import equation_balancer as eb
from amt.artifacts import geometry_construction as gc
from amt.artifacts.registry import ArtifactError
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.session.store import Session
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
CFG = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
FE = ROOT / "app" / "frontend" / "src"
MARK = "@pytest.mark" + ".xfail"  # built in two parts so the slice 14 repo-wide guard does not match this file
SENT = "SENTINEL-דנה-0521234567"
LABEL_SPEC = {"template": "geometry-construction", "mode": gc.LABEL_MODE, "from_problem": "prob-py-01"}
PAIR_SPEC = {"template": "geometry-construction", "mode": gc.PAIR_MODE, "from_problem": "prob-tc-03"}
# bank oracles: hypotenuse of each labelling item (right angle at C)
HYP = {"prob-py-01": "AB", "prob-py-02": "AB", "prob-py-c1": "AB"}
VALUES = {"prob-py-01": "5", "prob-py-02": "12", "prob-py-c1": "10"}


def sess(c: TestClient, sid: str) -> Any:
    return c.app.state.store.get(sid)  # type: ignore[attr-defined]


def new_session(c: TestClient, lang: str = "en") -> str:
    return c.post("/api/sessions", json={"lang": lang}).json()["session_id"]


def inject(c: TestClient, sid: str, item_id: str, rung: int = 2, lang: str = "en", **kw: Any) -> str:
    art = gc.build(CUR.item(item_id), lang, rung, **kw)
    sess(c, sid).add_artifact(art)
    return art.artifact_id


def post(c: TestClient, sid: str, aid: str, kind: str, **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": kind, **body})


def art_events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    return [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"]


def keys_of(o: Any) -> set[str]:
    out: set[str] = set()
    if isinstance(o, dict):
        for k, v in o.items():
            out.add(k)
            out |= keys_of(v)
    elif isinstance(o, list):
        for v in o:
            out |= keys_of(v)
    return out


def sse(text: str) -> list[tuple[str, Any]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n")
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def roles_for(item_id: str, hyp: str | None = None) -> dict[str, str]:
    h = hyp or HYP[item_id]
    return {s: ("hypotenuse" if s == h else "leg") for s in ("AB", "AC", "BC")}


# ---- 1. slice 14 carried defects --------------------------------------------------------------------------------------------------
def test_d_s14_01_closed_prob_sy_02_worked_sequence_ends_with_y_as_a_number() -> None:
    art = eb.build(CUR.item("prob-sy-02"), "en", 4, mode="show_solution")
    texts = [s["line"]["text"].replace(" ", "") for s in art.render()["solution"]["steps"]]
    assert "x=3" in texts and "y=5" in texts, texts


def test_d_s14_02_and_03_fixes_are_in_the_client_source() -> None:
    """02 equal-sign alignment and 03 (a) `result: none` read as no change, (b) distinct line names: confirmed by the browser run
    (tests/e2e/slice14_equation_balancer_browser.mjs, exit 0); this test only checks the source hints exist."""
    src = (FE / "artifacts" / "EquationBalancer.tsx").read_text(encoding="utf-8")
    assert '"none"' in src or "'none'" in src, "client must treat result none explicitly"
    en = json.loads((FE / "i18n" / "en.json").read_text(encoding="utf-8"))
    assert en["eb.group.lineFirst"] != en["eb.group.lineSecond"]


def test_d_s14_04_ruling_after_max_steps_the_answer_row_stays_open_and_the_old_pin_is_not_stale() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        art = eb.build(CUR.item("prob-sy-03"), "en", 2)
        sess(c, sid).add_artifact(art)
        step = {"op": "subtract_equations", "operand": None, "target": None, "eq": 1, "eq2": 2}
        for _ in range(8):
            post(c, sid, art.artifact_id, "step_completed", step=step)
        assert post(c, sid, art.artifact_id, "step_completed", step=step).status_code == 422
        assert post(c, sid, art.artifact_id, "reset").status_code == 422
        assert post(c, sid, art.artifact_id, "answer_submitted", values={"x": "3", "y": "7/2"}).json() == {"result": "correct"}
    text = (ROOT / "tests" / "evals" / "test_slice14_equation_balancer_qa.py").read_text(encoding="utf-8")
    assert "answer_row_stays_open" in text and MARK not in text  # the slice 14 pin was updated to the ruling


# ---- 2. one hypotenuse (ruling 4) -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("item_id", sorted(HYP))
@pytest.mark.parametrize("n_hyp", [0, 2, 3])
def test_a_role_map_without_exactly_one_hypotenuse_is_422_no_event_and_not_an_attempt(item_id: str, n_hyp: int) -> None:
    sides = ["AB", "AC", "BC"]
    roles = {s: ("hypotenuse" if i < n_hyp else "leg") for i, s in enumerate(sides)}
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, item_id)
        r = post(c, sid, a, "answer_submitted", roles=roles)
        assert r.status_code == 422 and r.json()["detail"] == "params_invalid"
        assert art_events(c, sid) == []
        right = post(c, sid, a, "answer_submitted", roles=roles_for(item_id))
        assert right.json() == {"result": "correct"}
        assert [e["attempt_n"] for e in art_events(c, sid) if e["kind"] == "answer_submitted"] == [1]  # the 422 was not counted


@pytest.mark.parametrize("item_id", sorted(HYP))
def test_each_single_hypotenuse_choice_is_graded_by_the_bank_geometry_not_by_the_client(item_id: str) -> None:
    for h in ("AB", "AC", "BC"):
        with TestClient(create_app(CFG)) as c:
            sid = new_session(c)
            a = inject(c, sid, item_id)
            res = post(c, sid, a, "answer_submitted", roles=roles_for(item_id, h)).json()["result"]
            assert res == ("correct" if h == HYP[item_id] else "partial")


# ---- 3. interaction cap 40 (ruling 5) ---------------------------------------------------------------------------------------------
def test_interactions_stop_at_40_then_check_and_reset_still_work_and_never_exceed_60() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-py-02")
        for _ in range(40):
            assert post(c, sid, a, "interaction").json() == {"result": "none"}
        assert len(art_events(c, sid)) == 40
        for _ in range(5):  # the 41st on: ignored, 200, no event
            r = post(c, sid, a, "interaction")
            assert r.status_code == 200 and r.json() == {"result": "none"}
        assert len(art_events(c, sid)) == 40
        assert post(c, sid, a, "reset").json() == {"result": "reset"}
        assert post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02", "AC")).json() == {"result": "partial"}
        assert post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02")).json() == {"result": "correct"}
        assert len(art_events(c, sid)) == 40 + 1 + 1 + 2  # reset, partial, correct + its step_completed
        assert post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02")).status_code == 422  # locked


def test_boundary_the_40th_interaction_is_stored_and_the_41st_is_not() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-py-01")
        for _ in range(39):
            post(c, sid, a, "interaction")
        assert len(art_events(c, sid)) == 39
        post(c, sid, a, "interaction")
        assert len(art_events(c, sid)) == 40
        post(c, sid, a, "interaction")
        assert len(art_events(c, sid)) == 40


def test_hard_cap_60_events_ignored_without_error_even_for_resets_and_wrong_checks() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-tc-03", rung=2)
        wrong = {"pairs": [["A", "E"], ["B", "F"], ["C", "D"]]}
        for _ in range(40):
            post(c, sid, a, "interaction")
        for _ in range(10):
            post(c, sid, a, "reset")
        for _ in range(10):
            assert post(c, sid, a, "answer_submitted", **wrong).status_code == 200
        assert len(art_events(c, sid)) == 60
        r = post(c, sid, a, "answer_submitted", pairs=[["A", "D"], ["B", "E"], ["C", "F"]])
        assert r.status_code == 200 and r.json() == {"result": "none"}
        assert len(art_events(c, sid)) == 60


# ---- 4. ladder: nothing revealing before rung 4 ----------------------------------------------------------------------------------
@pytest.mark.parametrize("item_id", ["prob-py-01", "prob-py-02", "prob-py-c1", "prob-tc-03"])
@pytest.mark.parametrize("rung", [1, 2, 3])
def test_no_solution_key_role_value_or_pairing_in_any_payload_below_rung_4(item_id: str, rung: int) -> None:
    payload = gc.build(CUR.item(item_id), "en", rung).render()
    blob = json.dumps(payload)
    assert not ({"solution", "roles", "correspondence", "pairs", "hypotenuse", "answer"} & keys_of(payload))
    scan = blob.replace(gc.LABEL_MODE, "").replace(gc.PAIR_MODE, "")  # the mode name is not a role
    assert "hypotenuse" not in scan and "leg" not in scan.lower()
    if item_id in VALUES:
        assert f'"{VALUES[item_id]}"' not in blob and f">{VALUES[item_id]}<" not in blob
        assert "?" in blob or "unknown" in blob  # the unknown is named, never valued


@pytest.mark.parametrize("item_id,mode", [("prob-py-01", None), ("prob-tc-03", None)])
@pytest.mark.parametrize("rung", [1, 2, 3])
def test_show_solution_is_refused_at_rungs_1_to_3(item_id: str, mode: str | None, rung: int) -> None:
    with pytest.raises(ArtifactError) as e:
        gc.build(CUR.item(item_id), "en", rung, mode="show_solution")
    assert e.value.reason_code == "mode_not_allowed_at_rung"
    art = gc.build(CUR.item(item_id), "en", 4, mode="show_solution")
    assert art.render()["mode"] == "show_solution" and "solution" in art.render()
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        sess(c, sid).add_artifact(art)
        assert post(c, sid, art.artifact_id, "interaction").status_code == 422  # a worked figure does not act


def test_worked_figure_states_no_length_for_the_unknown() -> None:
    for i, v in VALUES.items():
        sol = gc.build(CUR.item(i), "en", 4, mode="show_solution").render()["solution"]
        assert not re.search(rf"(?<!\d){v}(?!\d)", json.dumps(sol)), (i, sol)


# ---- 5. wiring with the persona script (P03) -------------------------------------------------------------------------------------
def turn(c: TestClient, sid: str) -> list[tuple[str, Any]]:
    return sse(c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).text)


def test_p03_script_attaches_the_figure_at_rung_2_only_and_the_check_question_follows_a_correct_answer() -> None:
    doc = yaml.safe_load((CFG.data_dir / "mock_replies.yaml").read_text(encoding="utf-8"))
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == "P03")
    attached = [(i, s["rung_after"]) for i, s in enumerate(sc["steps"]) for m in s["messages"] if (m.get("artifact") or {}).get("template") == "geometry-construction"]
    assert attached and all(r == 2 for _, r in attached), attached  # attached at rung 2 (acting mode), never at a revealing rung
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P03", "lang": "en"}).json()["session_id"]
        fig = None
        wire = ""
        for _ in range(4):
            if fig:
                break
            out = turn(c, sid)
            wire += json.dumps(out)
            fig = next((d for n, d in out if n == "artifact"), None)
        assert fig and fig["template_id"] == "geometry-construction" and fig["mode"] == gc.LABEL_MODE
        assert sess(c, sid).tutor.rung == 2
        assert not ({"solution", "roles", "correspondence"} & keys_of(fig))
        assert "hypotenuse" not in json.dumps(fig).replace(gc.LABEL_MODE, "")
        aid = fig["artifact_id"]
        assert post(c, sid, aid, "answer_submitted", roles=roles_for("prob-py-01", "AC")).json() == {"result": "partial"}
        assert post(c, sid, aid, "answer_submitted", roles=roles_for("prob-py-01")).json() == {"result": "correct"}
        out = turn(c, sid)
        starts = [d["kind"] for n, d in out if n == "message_start"]
        assert starts[-1] == "check_question" and starts.count("check_question") == 1
        assert sess(c, sid).tutor.check_pending
        signals = [e for e in sess(c, sid).tutor.events if e["event"] == "signal"]
        assert all(e["signal_id"] != "wrong_streak" or e["counter_value"] <= 1 for e in signals)  # partial adds no wrong_streak


def test_planner_filter_a_deferred_mode_item_gives_text_only_and_no_artifact_failed() -> None:
    s = Session(id="s", grade=8, track="standard", lang="en", last_seen=0.0)
    s.tutor.rung = 2
    for item_id in ("prob-py-03", "prob-py-04", "prob-tc-01", "prob-tc-02", "prob-tc-04"):
        it = CUR.item(item_id)
        if (it.get("artifact") or {}).get("template") != "geometry-construction":
            continue
        assert not gc.eligible(it)
    assert not any(e["event"] == "artifact_failed" for e in s.tutor.events)


def test_scripted_persona_sessions_add_no_signal_from_geometry_events() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P03", "lang": "en"}).json()["session_id"]
        fig = None
        for _ in range(4):
            if fig:
                break
            fig = next((d for n, d in turn(c, sid) if n == "artifact"), None)
        assert fig
        before = len([e for e in sess(c, sid).tutor.events if e["event"] == "signal"])
        post(c, sid, fig["artifact_id"], "interaction")
        post(c, sid, fig["artifact_id"], "answer_submitted", roles=roles_for("prob-py-01", "BC"))
        assert len([e for e in sess(c, sid).tutor.events if e["event"] == "signal"]) == before


# ---- 6. teacher view -------------------------------------------------------------------------------------------------------------
def test_teacher_rows_name_the_template_with_glossary_term_and_leak_nothing() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-py-02")
        post(c, sid, a, "interaction")
        post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02", "AC"))
        post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02"))
        for lang, name in (("en", "Geometric drawing"), ("he", CUR.term("geometric-drawing", "he"))):
            rows = c.get(f"/api/sessions/{sid}/events", params={"lang": lang}).json()["teacher_rows"]
            assert rows and {r["template"] for r in rows} == {name}
            blob = json.dumps(rows, ensure_ascii=False)
            assert not re.search(r"MC-|\bAB\b|\b12\b|hypotenuse|roles", blob), blob
        tv = json.dumps(c.get(f"/api/sessions/{sid}/teacher-view", params={"lang": "he"}).json(), ensure_ascii=False)
        assert sid not in tv and a not in tv and "roles" not in tv
    assert CUR.term("geometric-drawing", "he") == "שרטוט גיאומטרי"


# ---- 7. privacy ----------------------------------------------------------------------------------------------------------------------
ART_EVENT_KEYS = {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}


def test_events_hold_ids_enums_and_counts_only_and_malformed_bodies_leave_no_event() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-py-02")
        post(c, sid, a, "interaction")
        post(c, sid, a, "answer_submitted", roles={"AB": SENT, "AC": "leg", "BC": "leg"})  # 422
        post(c, sid, a, "answer_submitted", roles={SENT: "leg", "AC": "leg", "BC": "leg"})  # 422
        post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02", "AC"))
        post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02"))
        ev = art_events(c, sid)
        assert len(ev) == 4  # interaction, partial, correct, step_completed
        for e in ev:
            assert set(e) <= ART_EVENT_KEYS and e["template_id"] == "geometry-construction", e
        blob = json.dumps(sess(c, sid).tutor.events, ensure_ascii=False)
        for bad in ("hypotenuse", "roles", "AB", "AC", "BC", "12", SENT, "0521234567", sid, a):
            assert bad not in blob.replace(gc.ROLE_MC, ""), bad


def test_logs_carry_no_roles_pairs_lengths_ids_or_hebrew(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger().setLevel(logging.DEBUG)
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "he"}).json()["session_id"]
        a = inject(c, sid, "prob-py-02", lang="he")
        b = inject(c, sid, "prob-tc-03", lang="he")
        for _ in range(42):
            post(c, sid, a, "interaction")
        post(c, sid, a, "answer_submitted", roles={"AB": SENT, "AC": "leg", "BC": "leg"})
        post(c, sid, a, "answer_submitted", roles={"AB": "leg", "AC": "leg", "BC": "leg"})  # 422 zero hypotenuse
        post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02", "BC"))
        post(c, sid, a, "answer_submitted", roles=roles_for("prob-py-02"))
        post(c, sid, b, "answer_submitted", pairs=[["A", "E"], ["B", "F"], ["C", "D"]])
        post(c, sid, b, "answer_submitted", pairs=[["A", "D"], ["B", "E"], ["C", "F"]])
        post(c, sid, b, "reset")
        c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": "he"})
        c.post(f"/api/sessions/{sid}/end")
    recs = [r for r in caplog.records if r.name.split(".")[0] not in ("httpx", "httpcore", "asyncio")]
    msgs = "\n".join(r.getMessage() for r in recs)
    text = msgs + "\n".join(str(r.__dict__) for r in recs)
    assert recs
    for bad in (SENT, "0521234567", sid, a, b, "MC-", "hypotenuse", "roles", "pairs", "correspondence", "'AB'", '"AB"'):
        assert bad not in text, bad
    assert not re.search("[֐-׿]", msgs)


def test_session_end_drops_the_record_and_repr_hides_the_key() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-py-01")
        art = sess(c, sid).artifacts[a]
        assert "hypotenuse" not in repr(art).replace(gc.LABEL_MODE, "") and "correspondence" not in repr(art) and "Fraction" not in repr(art)
        assert c.post(f"/api/sessions/{sid}/end").status_code == 204
        assert post(c, sid, a, "interaction").status_code in (404, 410)


# ---- 8. strings, glossary, rendering rules ----------------------------------------------------------------------------------------
HE = json.loads((FE / "i18n" / "he.json").read_text(encoding="utf-8"))
EN = json.loads((FE / "i18n" / "en.json").read_text(encoding="utf-8"))
META = json.loads((FE / "i18n" / "strings.meta.json").read_text(encoding="utf-8"))["keys"]
GLOSS = {t["id"]: t for t in yaml.safe_load((CFG.curriculum_dir / "v0.9" / "glossary.yaml").read_text(encoding="utf-8"))["terms"]}
GC_KEYS = sorted(k for k in EN if k.startswith("gc."))


def test_gc_strings_exist_in_both_languages_are_unverified_and_have_no_hard_typed_hebrew_math_terms() -> None:
    assert GC_KEYS and {k for k in HE if k.startswith("gc.")} == set(GC_KEYS)
    for k in GC_KEYS:
        assert HE[k].strip() and EN[k].strip(), k
        assert META[k].get("he") is False and META[k].get("en") is False, k
        for m in re.findall(r"\{term:([a-z0-9-]+)\}", HE[k] + EN[k]):
            assert m in GLOSS, (k, m)
    hard = {GLOSS[t]["he"] for t in ("hypotenuse", "leg", "vertex", "triangle", "side-of-polygon") if "he" in GLOSS[t]}
    for k in GC_KEYS:
        for h in hard:
            assert h not in HE[k], (k, h)  # the term must come through {term:id}


def test_role_tag_strings_reuse_the_role_labels_and_the_new_tag_has_no_digit_or_new_key() -> None:
    assert HE["gc.role.leg"] == "{term:leg}" and EN["gc.role.hypotenuse"] == "{term:hypotenuse}"
    assert not [k for k in GC_KEYS if "tag" in k and "pair" not in k]  # ruling 7: reuse gc.role.*, no new string


def test_feedback_strings_match_the_other_templates_and_state_nothing() -> None:
    for lang, d in (("he", HE), ("en", EN)):
        assert d["gc.feedbackCorrect"] == d["eb.feedbackCorrect"]
        assert d["gc.feedbackPartial"] == d["eb.feedbackPartial"]
        assert d["gc.feedbackIncorrect"] == d["eb.feedbackIncorrect"]
        for k in ("gc.feedbackPartial", "gc.feedbackIncorrect"):
            assert not re.search(r"\d|!", d[k]), (lang, k)


def test_no_geometry_content_is_hardcoded_in_app_code() -> None:
    """G5: items and numbers come from the bank; the module has no item id or canonical answer."""
    src = (ROOT / "app" / "backend" / "src" / "amt" / "artifacts" / "geometry_construction.py").read_text(encoding="utf-8")
    assert not re.search(r"prob-(py|tc)-", src)
    ts = (FE / "artifacts" / "GeometryConstruction.tsx").read_text(encoding="utf-8")
    assert not re.search(r"prob-(py|tc)-", ts) and not re.search("[֐-׿]", ts)


def test_only_the_four_expected_bank_items_attach_the_figure() -> None:
    owners = sorted(i for i, it in CUR._bank.items() if (it.get("artifact") or {}).get("template") == "geometry-construction" and gc.eligible(it))  # noqa: SLF001
    assert owners == ["prob-py-01", "prob-py-02", "prob-py-c1", "prob-tc-03"]
    sub = yaml.safe_load((CFG.curriculum_dir / "v0.9" / "demo-subset.yaml").read_text(encoding="utf-8"))
    assert "geometry-construction" in sub["artifact_template_coverage"]


def test_no_repo_wide_xfail_remains() -> None:
    for p in (ROOT / "tests").rglob("*.py"):
        assert MARK not in p.read_text(encoding="utf-8"), p
    assert routes  # imported for the wiring tests
