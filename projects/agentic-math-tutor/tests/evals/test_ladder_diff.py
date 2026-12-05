"""Ladder-config version diff (problem_bank_check.py logic): v0.6 to v0.9 chain passes, undeclared changes fail."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "scripts"))
from ladder_diff import diff_ladder  # noqa: E402


def _load(v: str) -> dict:
    return yaml.safe_load(
        (ROOT / "curriculum" / v / "ladder-config.yaml").read_text(encoding="utf-8")
    )


@pytest.fixture
def v06() -> dict:
    return _load("v0.6")


@pytest.fixture
def v07() -> dict:
    return _load("v0.7")


def test_v06_to_v07_passes_and_adds_only_the_declared_id(v06: dict, v07: dict) -> None:
    assert diff_ladder(v07, v06) == []
    assert set(v07["transition_reasons"]["engine_derived"]) - set(
        v06["transition_reasons"]["engine_derived"]
    ) == {"check_wrong_first_answer"}
    assert v07["ladder_config_version"] == v07["bound_curriculum_version"] == "0.7"


def test_everything_else_in_v07_equals_v06(v06: dict, v07: dict) -> None:
    a, b = copy.deepcopy(v06), copy.deepcopy(v07)
    for d in (a, b):
        d.pop("ladder_config_version"), d.pop("bound_curriculum_version")
    del b["transition_reasons"]["engine_derived"]["check_wrong_first_answer"]
    assert a == b


def test_undeclared_new_id_fails(v06: dict, v07: dict) -> None:
    bad = copy.deepcopy(v07)
    bad["transition_reasons"]["engine_derived"]["sneaky_id"] = {"meaning": "x"}
    assert any("undeclared ids ['sneaky_id']" in e for e in diff_ladder(bad, v06))


def test_declared_id_in_wrong_group_fails(v06: dict, v07: dict) -> None:
    bad = copy.deepcopy(v07)
    bad["transition_reasons"]["student_signal"].append("check_wrong_first_answer")
    assert diff_ladder(bad, v06)


def test_changed_or_removed_existing_id_fails(v06: dict, v07: dict) -> None:
    bad = copy.deepcopy(v07)
    bad["transition_reasons"]["engine_derived"]["followup_fail"]["threshold"] = "2"
    assert any("followup_fail" in e for e in diff_ladder(bad, v06))
    bad = copy.deepcopy(v07)
    del bad["transition_reasons"]["engine_derived"]["followup_fail"]
    assert any("followup_fail" in e for e in diff_ladder(bad, v06))


def test_changed_threshold_fails(v06: dict, v07: dict) -> None:
    bad = copy.deepcopy(v07)
    k = next(
        k
        for k in v06
        if isinstance(v06[k], dict) and k not in ("logging", "transition_reasons")
    )
    bad[k] = {**bad[k], "zz": 1}
    assert any(k in e for e in diff_ladder(bad, v06))


def _drive_p05_to_full_solution():
    """Real mock P05 up to turn 8: rung 4 shown, 4 to 3 full_solution_shown logged, the check posed and pending."""
    from dataclasses import replace

    from amt.config import Config
    from amt.main import create_app
    from fastapi.testclient import TestClient

    app = create_app(replace(Config(), mock_delay_ms=0))
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": "P05"}).json()["session_id"]
    for _ in range(8):
        assert c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).status_code == 200
    return app, app.state.store.get(sid).tutor


def test_p05_v1_wrong_first_check_answer_scenario() -> None:
    """Replay of P05-V1. The mock script has no wrong-first-check branch, so the baseline (turns 1-8) is the real scripted P05
    and the diverging turns A and B are fed as synthetic Steps built from the scenario spec into the tutor's step applier.
    Proves the trigger-id derivation and logging; it does not prove the answer checker classifies a typed answer (mock limit)."""
    from amt.curriculum.loader import Curriculum
    from amt.config import Config
    from amt.tutor.agent import TutorAgent
    from amt.tutor.script import Step

    spec = yaml.safe_load(
        (ROOT / "tests" / "evals" / "scenarios" / "p05_wrong_first_check_answer.yaml").read_text(encoding="utf-8")
    )
    assert spec["id"] == "P05-V1" and spec["curriculum_version"] == "0.9"
    app, st = _drive_p05_to_full_solution()
    assert st.after_solution and st.check_pending and st.rung == 4
    base = [(e["from"], e["to"], e["trigger_signal_ids"]) for e in st.events if e["event"] == "rung_transition"]
    assert base[-1] == (4, 3, ["full_solution_shown"])

    cfg = Config()
    agent = TutorAgent(None, Curriculum(cfg.curriculum_dir, cfg.curriculum_version))  # type: ignore[arg-type]
    for turn in spec["turns"]:  # fields come straight from the scenario spec, not hand-copied
        expect = tuple({"event": x["event"], **x["fields"]} for x in turn["expect"] if x["event"] != "rung_transition")
        rung_after = 1
        agent._apply(
            st,
            "P05",
            Step(after_turn=9, trigger=None, rung_after=rung_after, tags=(), messages=(), trigger_signal_ids=(), expect=expect),
        )

    moves = [(e["from"], e["to"], e["trigger_signal_ids"]) for e in st.events if e["event"] == "rung_transition"]
    after = moves[len(base):]
    assert after == [(3, 1, ["check_wrong_first_answer"])]  # exactly one, once per check, exclusive exit
    assert all(m[1] != 4 for m in after)  # never rung 4 on the check
    assert all("unaided_correct_step" not in m[2] for m in after)
    checks = [e for e in st.events if e["event"] == "check_question"]
    assert [(e["result"], e["attempt_number"]) for e in checks[-2:]] == [("incorrect", 1), ("correct", 2)]
    assert any(e["event"] == "signal" and e["signal_id"] == "wrong_streak" and e["counter_value"] == 1 for e in st.events)
    assert st.rung == 1 and st.after_solution is False
    # privacy (loop-plugin:minors-privacy): ids and coded fields only, within the logging allow-list, no student content
    allow = agent._allow
    for e in st.events:
        assert set(e) - {"event"} <= set(allow[e["event"]]) | {"ts", "seq"}, e
    blob = repr(st.events)
    assert "x > -3" not in blob and "x >= 4" not in blob


# ----- v0.7 to v0.8 (ADR-0007 Amendment 3): exactly the declared allowances, no blanket exemption ---------------------


@pytest.fixture
def v08() -> dict:
    return _load("v0.8")


def _row(d: dict) -> dict:
    return next(r for r in d["teacher_view_row_types"]["rows"] if r["type"] == "artifact_interaction")


def test_v07_to_v08_passes_with_only_the_declared_changes(v07: dict, v08: dict) -> None:
    assert diff_ladder(v08, v07) == []
    assert v08["ladder_config_version"] == v08["bound_curriculum_version"] == "0.8"
    a, b = copy.deepcopy(v07), copy.deepcopy(v08)
    for d in (a, b):
        d.pop("ladder_config_version"), d.pop("bound_curriculum_version")
        d["artifact_events"]["rung_policy"].pop("worked_example_flag", None)
        r = _row(d)
        r["detail"] = ["template_id", "result_label"]
        r.pop("result_label_map", None)
        r["never_show"] = ["anything_not_in_the_allow_list"]
    assert a == b  # nothing outside the declared allowances differs


def test_v06_to_v08_still_checks_the_v07_addition_only_once(v06: dict, v08: dict) -> None:
    assert diff_ladder(v08, v06) == []  # the v0.7 id plus the v0.8 allowances, still nothing undeclared


@pytest.mark.parametrize(
    "mutate, needle",
    [
        (lambda d: d["artifact_events"]["rung_policy"].update(extra_flag=True), "undeclared keys ['extra_flag']"),
        (
            lambda d: d["artifact_events"]["rung_policy"]["student_acting_modes_allowed_at_rungs"].append(4),
            "student_acting_modes_allowed_at_rungs",
        ),
        (lambda d: d["artifact_events"]["rung_policy"].pop("on_violation"), "on_violation"),
        (lambda d: d["artifact_events"].update(new_key=1), "undeclared key new_key"),
        (lambda d: d["artifact_events"]["forbidden_fields"].remove("answer"), "forbidden_fields"),
        (lambda d: d["artifact_events"]["kind_values"].append("hint"), "kind_values"),
        (lambda d: _row(d).update(detail=["template_id", "result_label", "attempt_n"]), "detail must change"),
        (lambda d: _row(d).update(detail=["template_id", "result"]), "detail must change"),
        (lambda d: _row(d)["never_show"].append("template_id"), "never_show gained undeclared items ['template_id']"),
        (lambda d: _row(d)["never_show"].remove("mc_id"), "never_show"),
        (lambda d: _row(d)["never_show"].remove("anything_not_in_the_allow_list"), "never_show lost"),
        (lambda d: _row(d).update(extra_key=1), "undeclared keys ['extra_key']"),
        (lambda d: _row(d).update(from_events=["artifact_event"]), "from_events changed"),
        (lambda d: d["teacher_view_row_types"]["rows"][0].update(from_events=["x"]), "rows[problem_start] changed"),
        (lambda d: d["teacher_view_row_types"]["rows"].pop(0), "added, removed or reordered"),
        (lambda d: d["teacher_view_row_types"]["rows"].reverse(), "reordered or retyped"),
        (lambda d: d["teacher_view_row_types"].update(artifact_row_cap={"max_artifact_rows_per_problem": 9}), "artifact_row_cap"),
        (lambda d: d["teacher_view_row_types"].update(new_top=1), "undeclared key new_top"),
        (lambda d: d["teacher_view_row_types"]["not_rows"].remove("signal"), "not_rows"),
    ],
)
def test_v08_undeclared_variations_fail(v07: dict, v08: dict, mutate, needle: str) -> None:
    bad = copy.deepcopy(v08)
    mutate(bad)
    errs = diff_ladder(bad, v07)
    assert any(needle in e for e in errs), (needle, errs)


def test_worked_example_flag_must_not_become_a_blanket_exemption(v07: dict, v08: dict) -> None:
    bad = copy.deepcopy(v08)
    bad["artifact_events"]["result_values"] = ["correct"]  # a sibling of rung_policy: still compared
    assert any("result_values" in e for e in diff_ladder(bad, v07))
    bad = copy.deepcopy(v08)
    bad["artifact_events"]["field_rules"]["attempt_n"] = "x"
    assert any("field_rules" in e for e in diff_ladder(bad, v07))


# ---- v0.8 -> v0.9 (cycle 45, free-try matcher): exactly one added event, coded fields only --------------------------------------------
@pytest.fixture
def v09() -> dict:
    return _load("v0.9")


def test_v08_to_v09_passes_and_adds_only_free_input_routed(v08: dict, v09: dict) -> None:
    assert diff_ladder(v09, v08) == []
    assert set(v09["logging"]["events"]) - set(v08["logging"]["events"]) == {"free_input_routed"}
    forbidden = set(v09["logging"].get("forbidden_fields", []))
    assert not forbidden & set(v09["logging"]["events"]["free_input_routed"])  # no field that could hold typed text


def test_v06_to_v09_chain_still_passes(v06: dict, v09: dict) -> None:
    assert diff_ladder(v09, v06) == []


def test_undeclared_added_event_fails(v08: dict, v09: dict) -> None:
    bad = copy.deepcopy(v09)
    bad["logging"]["events"]["typed_text_seen"] = ["text"]
    assert any("undeclared event typed_text_seen" in e for e in diff_ladder(bad, v08))


@pytest.mark.parametrize("field", ["typed_text", "math_span", "matched_cue"])
def test_free_input_routed_with_an_extra_field_fails(v08: dict, v09: dict, field: str) -> None:
    bad = copy.deepcopy(v09)
    bad["logging"]["events"]["free_input_routed"].append(field)
    assert any("free_input_routed fields differ" in e for e in diff_ladder(bad, v08))


def test_free_input_routed_missing_a_field_fails(v08: dict, v09: dict) -> None:
    bad = copy.deepcopy(v09)
    bad["logging"]["events"]["free_input_routed"].remove("offer_size")
    assert any("free_input_routed fields differ" in e for e in diff_ladder(bad, v08))
