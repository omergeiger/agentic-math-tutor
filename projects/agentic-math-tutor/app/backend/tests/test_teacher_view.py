"""Teacher view model (slice 11, ADR-0011, docs/pedagogy/teacher-view-spec.md): rows 1:1 from allow-listed events, no content,
no identity, strict input, lifecycle. Mock provider and synthetic personas only."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.teacher.view_model import ViewCatalog, ViewContext, build_teacher_view, source_badge
from amt.tutor.mastery import mastery_state

CFG = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
NAMES = yaml.safe_load((CFG.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
CAT = ViewCatalog.from_curriculum(CUR, NAMES)
I18N = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n"
STRINGS = {lang: json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("he", "en")}
FORBIDDEN = CUR.ladder["artifact_events"]["forbidden_fields"]
SKILL = "alg-8-inequality-1var"


def ctx(**kw: Any) -> ViewContext:
    base: dict[str, Any] = {
        "persona_id": "P05",
        "grade": 8,
        "track": "standard",
        "lang": "he",
        "completed": True,
    }
    return ViewContext(**{**base, **kw})


def started(n: int = 1, skill: str = SKILL) -> dict[str, Any]:
    return {"event": "problem_started", "skill_id": skill, "grade": 8, "track": "standard", "problem_seq": n}


def closed(outcome: str, role: str = "main", **kw: Any) -> dict[str, Any]:
    return {"event": "problem_closed", "outcome": outcome, "role": role, **kw}


def trans(a: int, b: int, *ids: str) -> dict[str, Any]:
    return {"event": "rung_transition", "from": a, "to": b, "trigger_signal_ids": list(ids)}


def art(result: str, kind: str = "answer_submitted", **kw: Any) -> dict[str, Any]:
    return {
        "event": "artifact_event",
        "template_id": "quick-quiz",
        "kind": kind,
        "result": result,
        "attempt_n": 1,
        "step_index": None,
        "mc_id": None,
        **kw,
    }


def keys_of(msg: Any) -> set[str]:
    """Every string-table key used inside a message."""
    if isinstance(msg, dict):
        found = {msg["s"]} if "s" in msg else set()
        for v in (msg.get("p") or {}).values():
            found |= keys_of(v)
        for v in msg.get("join", []):
            found |= keys_of(v)
        return found
    return set()


def view(events: list[dict[str, Any]], lang: str = "en", **kw: Any) -> dict[str, Any]:
    return build_teacher_view(events, ctx(**kw), CAT, lang)


def types(v: dict[str, Any]) -> list[str]:
    return [r["type"] for r in v["path"]]


def play(persona: str, lang: str = "en") -> tuple[TestClient, str]:
    c = TestClient(create_app(CFG))
    sid = c.post("/api/sessions", json={"persona_id": persona, "lang": lang}).json()["session_id"]
    for _ in range(14):
        if "scripted_end" in c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": lang}).text:
            break
    return c, sid


# -- rows from events -------------------------------------------------------------------------------------------------


def test_p05_row_sequence_and_region_s() -> None:
    c, sid = play("P05")
    v = c.get(f"/api/sessions/{sid}/teacher-view?lang=en").json()
    assert v["header"]["status"] == "completed" and v["header"]["persona"] == "P05"
    assert types(v) == [
        "problem_start", "misconception", "escalation", "escalation", "stepping_stone", "escalation",
        "de_escalation", "problem_closed", "de_escalation", "check_question",
    ]  # fmt: skip
    (row,) = v["summary"]
    assert (row["solved_alone"], row["solved_guided"], row["solution_shown"], row["not_secured"]) == (
        0,
        0,
        1,
        False,
    )
    assert row["mastery"] == {"s": "masteryStruggling"} and row["source"] == {"s": "sourceMoe"}
    assert [m["id"] for m in v["misconceptions"]] == ["MC-no-flip-on-negative-multiply"]
    assert v["misconceptions"][0]["count"] == 1


def test_p05_ladder_rows_name_support_levels_and_reasons_not_numbers() -> None:
    c, sid = play("P05")
    rows = c.get(f"/api/sessions/{sid}/teacher-view?lang=en").json()["path"]
    esc = [r["detail"]["p"] for r in rows if r["type"] in ("escalation", "de_escalation")]
    assert [(p["from"], p["to"]) for p in esc] == [
        ({"s": "supportLevel_socratic"}, {"s": "supportLevel_guided"}),
        ({"s": "supportLevel_guided"}, {"s": "supportLevel_easier"}),
        ({"s": "supportLevel_guided"}, {"s": "supportLevel_full"}),
        ({"s": "supportLevel_full"}, {"s": "supportLevel_check"}),
        ({"s": "supportLevel_check"}, {"s": "supportLevel_socratic"}),
    ]
    first = esc[0]["reason"]["join"][0]
    assert first == {"s": "reasonCounter", "p": {"reason": {"s": "reason_wrong_streak"}, "n": {"ltr": "2"}}}
    k = CUR.min_guided_steps("standard")
    assert esc[2]["reason"] == {
        "join": [{"s": "reasonAfterGuidedSteps", "p": {"k": {"ltr": str(k)}}}],
        "sep": ", ",
    }
    assert esc[3]["reason"]["join"] == [{"s": "reason_full_solution_shown"}]
    assert esc[4]["reason"]["join"] == [{"s": "reason_unaided_correct_step"}]


def test_p08_worked_example_rows_and_badge_off_after_return() -> None:
    c, sid = play("P08")
    v = c.get(f"/api/sessions/{sid}/teacher-view?lang=en").json()
    assert types(v)[:4] == ["problem_start", "preference", "mode_switch", "example_shown"]
    assert types(v).count("followup") == 2 and types(v).count("mode_return") == 1
    fails = [r["detail"]["p"]["result"] for r in v["path"] if r["type"] == "followup"]
    assert fails[1]["join"][1] == {"s": "rowFollowupFailCount", "p": {"n": {"ltr": "2"}}}
    ret = next(r for r in v["path"] if r["type"] == "mode_return")
    assert ret["detail"]["p"]["n"] == {"ltr": "2"}
    assert v["header"]["worked_example_badge"] is False
    closed_row = next(r for r in v["path"] if r["type"] == "problem_closed")
    assert {"s": "supportLevel_check"} in closed_row["detail"]["join"]  # the follow-up close carries its role


def test_p07_badge_on_at_the_end_and_no_mode_return_row() -> None:
    c, sid = play("P07")
    v = c.get(f"/api/sessions/{sid}/teacher-view?lang=en").json()
    assert v["header"]["worked_example_badge"] is True and "mode_return" not in types(v)
    assert types(v) == [
        "problem_start",
        "preference",
        "mode_switch",
        "example_shown",
        "followup",
        "example_shown",
        "followup",
    ]


def test_unused_stepping_stone_is_not_a_row_and_used_one_has_reason_and_outcome() -> None:
    off = {"event": "stepping_stone", "used": False, "reason_code": "not_used", "outcome": None}
    on = {
        "event": "stepping_stone",
        "used": True,
        "reason_code": "prerequisite_gap",
        "outcome": "solved_guided",
    }
    v = view([started(), off, on, closed("solved_guided")])
    assert types(v) == ["problem_start", "stepping_stone", "problem_closed"]
    d = v["path"][1]["detail"]
    assert keys_of(d) == {
        "rowSteppingStoneDetail",
        "stoneReason_prerequisite_gap",
        "rowSteppingStoneOutcome",
        "outcomeSolvedGuided",
    }


def test_check_rows_one_per_event_and_non_final_results_have_rows_without_a_gap() -> None:
    """D-S11-03: every check_question event is a row; partial then pass reads attempt 1 twice (no gap); no renumbering."""
    ev = [
        started(),
        {"event": "check_question", "result": "fail", "attempt_number": 1, "level": "easier"},
        {"event": "check_question", "result": "partial", "attempt_number": 2, "level": "equal"},
        {"event": "check_question", "result": "none", "attempt_number": 2, "level": "equal"},
        {"event": "check_question", "result": "pass", "attempt_number": 2, "level": "equal"},
    ]
    rows = view(ev)["path"]
    assert [r["detail"]["p"]["result"]["s"] for r in rows[1:]] == [
        "resultFail",
        "resultPartial",
        "resultNotFinished",
        "resultPass",
    ]
    assert [r["detail"]["p"]["n"]["ltr"] for r in rows[1:]] == ["1", "2", "2", "2"]
    ev2 = [
        started(),
        {"event": "check_question", "result": "partial", "attempt_number": 1, "level": "easier"},
        {"event": "check_question", "result": "pass", "attempt_number": 1, "level": "easier"},
    ]
    assert [r["detail"]["p"]["n"]["ltr"] for r in view(ev2)["path"][1:]] == ["1", "1"]


def test_check_row_with_unknown_result_is_an_error_not_an_omission() -> None:
    bad = {"event": "check_question", "result": "maybe", "attempt_number": 1, "level": "easier"}
    with pytest.raises(ValueError):
        view([started(), bad])


@pytest.mark.parametrize(
    ("outcome", "key"),
    [
        ("solved_alone", "outcomeSolvedAlone"),
        ("solved_guided", "outcomeSolvedGuided"),
        ("shown_solution", "outcomeShownSolution"),
        ("unresolved", "outcomeUnresolved"),
    ],
)
def test_used_stone_row_carries_every_outcome_and_unmapped_is_an_error(outcome: str, key: str) -> None:
    stone = {"event": "stepping_stone", "used": True, "reason_code": "step_failing", "outcome": outcome}
    assert key in keys_of(view([started(), stone])["path"][1]["detail"])
    with pytest.raises(ValueError):
        view([started(), {**stone, "outcome": "gave_up"}])


def test_signal_and_artifact_shown_and_interaction_events_are_not_rows() -> None:
    ev = [
        started(),
        {"event": "signal", "signal_id": "wrong_streak", "counter_value": 1},
        {
            "event": "artifact_shown",
            "template_id": "quick-quiz",
            "skill_id": SKILL,
            "problem_seq": 1,
            "source": "problem",
        },
        art("none", kind="interaction"),
        art("none", kind="step_completed"),
        {"event": "guardrail_redirect", "category": "x"},
    ]
    assert types(view(ev, completed=True)) == ["problem_start"]


def test_threshold_row_and_override_of_guided_steps() -> None:
    ev = [
        started(),
        {
            "event": "threshold_adjusted",
            "parameter": "min_guided_steps",
            "old": 3,
            "new": 4,
            "cause": "stated_preference",
        },
        trans(2, 4, "wrong_streak"),
    ]
    v = view(ev)
    assert v["path"][1]["type"] == "threshold_adjustment"
    assert keys_of(v["path"][1]["detail"]) == {
        "rowThresholdDetail",
        "thresholdParam_min_guided_steps",
        "cause_stated_preference",
    }
    reason = v["path"][2]["detail"]["p"]["reason"]["join"][0]
    assert reason["s"] == "reasonAfterGuidedSteps"
    assert reason["p"]["k"] == {"ltr": "4"}  # the adjusted value, not a constant


def test_help_request_on_two_to_four_keeps_its_own_reason() -> None:
    v = view([started(), trans(2, 4, "help_request")])
    assert v["path"][1]["detail"]["p"]["reason"]["join"] == [{"s": "reason_help_request"}]


# -- artifact rows (D-S10-12) -----------------------------------------------------------------------------------------


def test_artifact_rows_merge_by_order_and_labels_follow_correctness_only() -> None:
    ev = [
        started(),
        art("incorrect", mc_id=None),
        {
            "event": "misconception_detected",
            "mc_id": "MC-root-of-sum-is-sum-of-roots",
            "skill_id": "num-8-roots",
        },
        art("incorrect", mc_id="MC-root-of-sum-is-sum-of-roots"),
        art("correct"),
        art("none", kind="reset", attempt_n=2) | {"result": "none"},
        {"event": "artifact_failed", "template_id": "quick-quiz", "reason_code": "render_error"},
    ]
    v = view(ev)
    assert types(v) == [
        "problem_start",
        "artifact_interaction",
        "misconception",
        "artifact_interaction",
        "artifact_interaction",
        "artifact_interaction",
        "artifact_interaction",
    ]
    labels = [r["detail"]["p"]["result"]["s"] for r in v["path"] if r["type"] == "artifact_interaction"]
    assert labels == [
        "artifactLabel_wrong",
        "artifactLabel_wrong",
        "artifactLabel_correct",
        "artifactLabel_reset",
        "artifactLabel_failed_to_render",
    ]
    assert v["path"][1]["detail"]["p"]["tool"] == NAMES["quick-quiz"]["en"]
    assert (
        v["misconceptions"][0]["count"] == 1
    )  # an artifact mc_id alone is never an entry; only the detection event is


def test_artifact_mc_id_alone_does_not_make_a_misconception_entry() -> None:
    v = view([started(), art("incorrect", mc_id="MC-no-flip-on-negative-multiply")])
    assert v["misconceptions"] == [] and "misconception" not in types(v)


def test_artifact_rows_collapse_after_the_cap_per_problem() -> None:
    cap = CAT.artifact_row_cap
    ev = [started(1)] + [art("incorrect") for _ in range(cap + 3)] + [started(2), art("correct")]
    rows = view(ev)["path"]
    first = [r for r in rows if r["type"] == "artifact_interaction"]
    assert len(first) == cap + 1 + 1
    collapsed = first[cap]["detail"]
    assert collapsed["s"] == "artifactRowCollapsed" and collapsed["p"]["n"] == {"ltr": "3"}
    assert first[-1]["detail"]["s"] == "rowArtifactDetail"  # the next problem counts again from zero


def test_artifact_detail_has_no_attempt_number() -> None:
    d = view([started(), art("incorrect", attempt_n=7)])["path"][1]["detail"]
    assert set(d["p"]) == {"tool", "result"}
    assert "{n}" not in STRINGS["en"]["rowArtifactDetail"] and "{n}" not in STRINGS["he"]["rowArtifactDetail"]


# -- region S ---------------------------------------------------------------------------------------------------------


def test_summary_counts_main_problems_only_and_match_close_rows() -> None:
    ev = [
        started(1), closed("solved_alone"),
        started(2), closed("solved_guided"),
        started(3), closed("shown_solution"),
        {"event": "check_question", "result": "pass", "attempt_number": 1, "level": "easier"},
        started(4), closed("solved_alone", role="check"),
        started(5), closed("solved_alone", role="stepping_stone"),
    ]  # fmt: skip
    v = view(ev)
    (row,) = v["summary"]
    assert (row["solved_alone"], row["solved_guided"], row["solution_shown"]) == (1, 1, 1)
    mains = [r for r in v["path"] if r["type"] == "problem_closed" and len(r["detail"]["join"]) == 1]
    assert len(mains) == row["solved_alone"] + row["solved_guided"] + row["solution_shown"]


def test_skill_not_secured_flag_clears_after_a_later_main_solved_alone() -> None:
    flagged = [started(1), closed("shown_solution", skill_not_secured=True)]
    v = view(flagged)
    assert v["summary"][0]["not_secured"] is True and v["summary"][0]["mastery"] == {"s": "masteryNotSecured"}
    assert v["path"][-1]["detail"]["join"][0]["p"]["outcome"] == {"s": "outcomeNotSecured"}
    cleared = view(flagged + [started(2), closed("solved_alone")])
    assert cleared["summary"][0]["not_secured"] is False


def test_skills_listed_in_order_of_first_problem_started() -> None:
    v = view(
        [started(1, "num-8-roots"), started(2, SKILL), closed("solved_alone"), started(3, "num-8-roots")]
    )
    assert [r["skill"] for r in v["summary"]] == [CUR.skills["num-8-roots"]["en"], CUR.skills[SKILL]["en"]]
    assert (
        view([started(1, "num-8-roots")], lang="he")["summary"][0]["skill"] == CUR.skills["num-8-roots"]["he"]
    )


def test_source_badge_never_shows_moe_for_spec_only_or_unverified() -> None:
    assert source_badge("MoE math_7_9.pdf grade 8 (teacher to confirm)") == "sourceMoe"
    assert source_badge("grade8-spec 2.1") == "sourceSpec"
    assert source_badge("unverified") == "sourceUnverified" and source_badge(None) == "sourceUnverified"
    for sk in CUR.skills.values():
        if str(sk.get("source", "")).startswith(("grade8-spec", "unverified")):
            assert source_badge(sk.get("source")) != "sourceMoe"


@pytest.mark.parametrize(
    ("outcomes", "not_secured", "expected"),
    [
        ([], False, "new"),
        (["shown_solution"], False, "struggling"),
        (["solved_alone"], False, "in_progress"),
        (["solved_alone", "solved_alone"], False, "mastered"),
        (["shown_solution", "solved_alone", "solved_alone"], False, "in_progress"),
        (["solved_guided", "solved_guided"], False, "in_progress"),
        (["shown_solution"], True, "not_secured"),
        ([], True, "not_secured"),  # D-S11-04: a flagged non-main close shows not_secured, never new
        (["solved_alone", "solved_alone"], True, "not_secured"),  # flag wins over mastered
        (["shown_solution", "shown_solution"], False, "struggling"),
    ],
)
def test_mastery_state_is_one_text_state(outcomes: list[str], not_secured: bool, expected: str) -> None:
    assert mastery_state(outcomes, not_secured, CUR.ladder["mastery"]) == expected


# -- region M ---------------------------------------------------------------------------------------------------------


def test_misconceptions_counted_per_id_in_first_detection_order() -> None:
    mc = lambda i: {"event": "misconception_detected", "mc_id": i, "skill_id": SKILL}  # noqa: E731
    ids = list(CUR.misconceptions)[:2]
    v = view([started(), mc(ids[1]), mc(ids[0]), mc(ids[1])])
    assert [(m["id"], m["count"]) for m in v["misconceptions"]] == [(ids[1], 2), (ids[0], 1)]
    assert v["misconceptions"][0]["name"] == CUR.misconceptions[ids[1]]["name_en"]
    assert (
        view([started(), mc(ids[0])], lang="he")["misconceptions"][0]["name"]
        == CUR.misconceptions[ids[0]]["name_he"]
    )


def test_unknown_misconception_id_is_dropped_not_invented() -> None:
    v = view([started(), {"event": "misconception_detected", "mc_id": "MC-nope", "skill_id": SKILL}])
    assert v["misconceptions"] == [] and types(v) == ["problem_start"]


# -- privacy and guardrails -------------------------------------------------------------------------------------------


def test_serialized_view_has_no_forbidden_field_session_id_or_clock() -> None:
    c, sid = play("P05")
    blob = c.get(f"/api/sessions/{sid}/teacher-view?lang=en").text
    data = json.loads(blob)

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                assert k not in FORBIDDEN and k not in {"session_id", "timestamp", "time", "id_session"}
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(data)
    assert sid not in blob


def test_view_never_contains_typed_text_from_a_free_try() -> None:
    sentinel = "SENTINEL-דנה-0521234567"
    c = TestClient(create_app(CFG))
    sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    c.post(f"/api/sessions/{sid}/turns", json={"text": f"I don't know {sentinel}", "lang": "en"})
    assert sentinel not in c.get(f"/api/sessions/{sid}/teacher-view").text


class _Strict:
    """Raises on any attribute the view model is not documented to read."""

    def __init__(self, inner: object, allowed: set[str]) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_allowed", allowed)

    def __getattr__(self, name: str) -> Any:
        if name not in object.__getattribute__(self, "_allowed"):
            raise AssertionError(f"view model read an undocumented attribute: {name}")
        return getattr(object.__getattribute__(self, "_inner"), name)


def test_view_model_reads_only_documented_inputs() -> None:
    cat = _Strict(CAT, set(ViewCatalog.__dataclass_fields__))
    c = _Strict(ctx(), set(ViewContext.__dataclass_fields__))
    events, _ = [started(), closed("solved_alone")], None
    assert build_teacher_view(events, c, cat, "en")["summary"]  # type: ignore[arg-type]
    import inspect

    assert list(inspect.signature(build_teacher_view).parameters) == [
        "events",
        "ctx",
        "catalog",
        "lang",
    ]  # no session handle


def test_every_emitted_string_key_exists_in_both_tables() -> None:
    c, sid = play("P05")
    needed: set[str] = set()
    for p in ("P05", "P07", "P08"):
        c, sid = play(p)
        v = c.get(f"/api/sessions/{sid}/teacher-view").json()
        for r in v["path"]:
            needed |= keys_of(r["label"]) | keys_of(r["detail"])
        for row in v["summary"]:
            needed |= keys_of(row["mastery"]) | keys_of(row["source"])
    extra = [
        view([started(), {"event": "threshold_adjusted", "parameter": p, "old": 1, "new": 2, "cause": ca}])
        for p in ("wrong_streak", "long_pause_s", "min_guided_steps", "worked_example_return_fails")
        for ca in ("track", "stated_preference")
    ]
    for v in extra:
        needed |= keys_of(v["path"][1]["detail"])
    for t in ("step_failing", "prerequisite_gap", "low_confidence_pattern"):
        needed |= keys_of(
            view([started(), {"event": "stepping_stone", "used": True, "reason_code": t, "outcome": None}])[
                "path"
            ][1]["detail"]
        )
    for pref in ("worked_examples", "try_alone", "hints_sooner"):
        needed |= keys_of(
            view([started(), {"event": "preference_stated", "preference_type": pref}])["path"][1]["detail"]
        )
    for tid in (
        "wrong_streak",
        "long_pause",
        "negative_reply",
        "help_request",
        "followup_fail",
        "unaided_correct_step",
        "full_solution_shown",
        "check_wrong_first_answer",
    ):
        needed |= keys_of(view([started(), trans(1, 2, tid)])["path"][1]["detail"])
    assert needed and not [k for k in needed if k not in STRINGS["he"] or k not in STRINGS["en"]]


def test_event_order_is_list_order_and_rows_are_numbered_from_one() -> None:
    v = view([started(), trans(1, 2, "wrong_streak"), closed("solved_guided")])
    assert [r["n"] for r in v["path"]] == [1, 2, 3]


# -- lifecycle --------------------------------------------------------------------------------------------------------


def test_in_progress_without_a_closed_problem_is_a_notice_only() -> None:
    v = view([started(), trans(1, 2, "wrong_streak")], completed=False)
    assert (
        v["notice"] == "inProgressNoProblem"
        and set(v) == {"header", "notice"}
        and v["header"]["status"] == "in_progress"
    )


def test_in_progress_with_a_closed_problem_is_the_full_view() -> None:
    v = view([started(), closed("solved_alone")], completed=False)
    assert v["notice"] is None and v["header"]["status"] == "in_progress" and v["path"] and v["summary"]


def test_header_has_versions_and_free_try_has_no_persona() -> None:
    v = build_teacher_view([started(), closed("solved_alone")], ctx(persona_id=None, lang="en"), CAT, "en")
    h = v["header"]
    assert (
        h["persona"] is None
        and h["curriculum_version"] == CUR.version
        and h["ladder_version"] == CUR.ladder_version
    )
    assert (h["grade"], h["track"], h["lang"]) == (8, "standard", "en")


def test_route_410_after_end_and_for_unknown_session_and_nothing_cached() -> None:
    c, sid = play("P05")
    ok = c.get(f"/api/sessions/{sid}/teacher-view")
    assert ok.status_code == 200 and ok.headers["cache-control"] == "no-store"
    c.post(f"/api/sessions/{sid}/end")
    gone = c.get(f"/api/sessions/{sid}/teacher-view")
    assert gone.status_code == 410 and "path" not in gone.text and "summary" not in gone.text
    assert c.get("/api/sessions/" + "0" * 32 + "/teacher-view").status_code == 410


def test_route_persona_in_progress_then_completed() -> None:
    c = TestClient(create_app(CFG))
    sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    first = c.get(f"/api/sessions/{sid}/teacher-view").json()
    assert first["header"]["status"] == "in_progress" and first["notice"] == "inProgressNoProblem"
    for _ in range(14):
        if "scripted_end" in c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).text:
            break
    assert c.get(f"/api/sessions/{sid}/teacher-view").json()["header"]["status"] == "completed"


def test_free_try_view_is_in_progress_and_shows_grade_track_language() -> None:
    c = TestClient(create_app(CFG))
    sid = c.post("/api/sessions", json={"grade": 9, "track": "basic", "lang": "en"}).json()["session_id"]
    h = c.get(f"/api/sessions/{sid}/teacher-view").json()["header"]
    assert (h["persona"], h["grade"], h["track"], h["lang"], h["status"]) == (
        None,
        9,
        "basic",
        "en",
        "in_progress",
    )


def test_not_secured_column_and_indicator_agree_for_every_flag_shape() -> None:
    """D-S11-04 invariant: 'Not secured: yes' if and only if the indicator is not_secured."""
    flagged = closed("shown_solution", role="check", skill_not_secured=True)
    cases = [
        [started(), flagged],  # only flagged close is a non-main close
        [started(), closed("shown_solution", skill_not_secured=True)],
        [
            started(),
            closed("shown_solution", skill_not_secured=True),
            closed("solved_alone"),
        ],  # lifted by a later main
        [started(), flagged, closed("solved_alone", role="check")],  # a check solved alone does not lift it
        [started(), closed("solved_alone")],
        [started()],
    ]
    for events in cases:
        row = view(events)["summary"][0]
        assert row["not_secured"] == (row["mastery"] == {"s": "masteryNotSecured"})
