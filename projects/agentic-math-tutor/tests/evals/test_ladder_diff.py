"""Ladder-config version diff (problem_bank_check.py logic): v0.6 to v0.7 passes, undeclared changes fail."""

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
    assert spec["id"] == "P05-V1" and spec["curriculum_version"] == "0.7"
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
