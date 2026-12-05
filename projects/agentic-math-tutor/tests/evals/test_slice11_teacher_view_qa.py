"""Slice 11 QA (cycle 32): teacher view for persona sessions on the mock provider, plus the developer-reported gaps pinned as strict xfails
(each flips to a failure when fixed, so the xfail marker must then be removed). Synthetic personas and sentinel text only."""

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
from amt.teacher.view_model import ViewCatalog, ViewContext, build_teacher_view

CFG = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
NAMES = yaml.safe_load((CFG.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
CAT = ViewCatalog.from_curriculum(CUR, NAMES)
FORBIDDEN = CUR.ladder["artifact_events"]["forbidden_fields"]
SENT = "SENTINEL-דנה-0521234567"
PATHS = {
    "P05": (9, ["problem_start", "misconception", "escalation", "escalation", "stepping_stone", "escalation", "de_escalation", "problem_closed", "de_escalation", "check_question"]),
    "P07": (3, ["problem_start", "preference", "mode_switch", "example_shown", "followup", "example_shown", "followup"]),
    "P08": (4, ["problem_start", "preference", "mode_switch", "example_shown", "misconception", "followup", "example_shown", "escalation", "followup", "mode_return", "problem_closed", "problem_start"]),
}  # fmt: skip


def run_session(pid: str, lang: str) -> tuple[dict[str, Any], str]:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": pid, "lang": lang}).json()["session_id"]
        for _ in range(PATHS[pid][0]):
            assert c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": lang}).status_code == 200
        r = c.get(f"/api/sessions/{sid}/teacher-view", params={"lang": lang})
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
        return r.json(), sid


def keys(o: Any) -> set[str]:
    if isinstance(o, dict):
        return set(o) | {k for v in o.values() for k in keys(v)}
    if isinstance(o, list):
        return {k for v in o for k in keys(v)}
    return set()


@pytest.mark.parametrize("lang", ["he", "en"])
@pytest.mark.parametrize("pid", sorted(PATHS))
def test_persona_teaching_path_and_no_leak(pid: str, lang: str) -> None:
    view, sid = run_session(pid, lang)
    assert [r["type"] for r in view["path"]] == PATHS[pid][1]
    assert view["header"]["persona"] == pid and view["header"]["status"] == "completed"
    blob = json.dumps(view, ensure_ascii=False)
    assert "SENTINEL" not in blob and "0521234567" not in blob and sid not in blob
    assert not (keys(view) & set(FORBIDDEN))
    assert "artifactLabel_partial" not in blob  # D-S10-12: no quiz partial
    assert all("result_label" not in r for r in view["path"])


def test_misconceptions_listed_for_p05_and_p08_only() -> None:
    assert [m["id"] for m in run_session("P05", "en")[0]["misconceptions"]] == ["MC-no-flip-on-negative-multiply"]
    assert [m["id"] for m in run_session("P08", "en")[0]["misconceptions"]] == ["MC-root-of-sum-is-sum-of-roots"]
    assert run_session("P07", "en")[0]["misconceptions"] == []


def test_ended_session_has_no_view() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P07", "lang": "en"}).json()["session_id"]
        assert c.post(f"/api/sessions/{sid}/end").status_code == 204
        assert c.get(f"/api/sessions/{sid}/teacher-view").status_code == 410


def view(events: list[dict[str, Any]]) -> dict[str, Any]:
    ctx = ViewContext("P05", 8, "standard", "en", True)
    return build_teacher_view(events, ctx, CAT, "en")


SK = "alg-8-inequality-1var"
START = {"event": "problem_started", "skill_id": SK, "grade": 8, "track": "standard", "problem_seq": 1}


# -- developer-reported gaps, classified in tests/reports/slice11-teacher-view-gate.md ----------------------------------


@pytest.mark.xfail(strict=True, reason="D-S11-02: stepping-stone outcome 'unresolved' has no string, the outcome part is silently dropped")
def test_gap_unresolved_stone_outcome_is_shown() -> None:
    v = view([START, {"event": "stepping_stone", "used": True, "reason_code": "step_failing", "outcome": "unresolved"}])
    row = next(r for r in v["path"] if r["type"] == "stepping_stone")
    assert "rowSteppingStoneOutcome" in json.dumps(row)


@pytest.mark.xfail(strict=True, reason="D-S11-03: a check_question with result partial/none yields no row, so attempt numbers skip")
def test_gap_check_question_partial_or_none_has_a_row() -> None:
    v = view([START, {"event": "check_question", "result": "none", "attempt_number": 1, "level": "easier"}])
    assert any(r["type"] == "check_question" for r in v["path"])


@pytest.mark.xfail(strict=True, reason="D-S11-04: a skill flagged not secured shows mastery 'new' when no main problem has closed")
def test_gap_not_secured_flag_and_mastery_agree() -> None:
    v = view([START, {"event": "problem_closed", "outcome": "shown_solution", "role": "check", "skill_not_secured": True}])
    row = v["summary"][0]
    assert not row["not_secured"] or row["mastery"] == {"s": "masteryNotSecured"}
