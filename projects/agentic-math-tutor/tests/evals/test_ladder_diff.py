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


@pytest.mark.skip(
    reason="next cycle: app pinned to curriculum v0.6; replay P05-V1 once the tutor uses check_wrong_first_answer (D-S3-03)"
)
def test_p05_v1_wrong_first_check_answer_scenario() -> None:
    spec = yaml.safe_load(
        (
            ROOT / "tests" / "evals" / "scenarios" / "p05_wrong_first_check_answer.yaml"
        ).read_text(encoding="utf-8")
    )
    assert spec["id"] == "P05-V1"
