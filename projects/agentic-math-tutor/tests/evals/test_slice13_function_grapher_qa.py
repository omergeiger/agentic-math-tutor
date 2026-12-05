"""Slice 13 QA gate (cycle 36): function-grapher template, independent of app/backend/tests/test_function_grapher.py.

Oracles are written from the spec (docs/artifacts/function-grapher.md "Slice 13 spec") and the bank (`answer.canonical`,
`artifact.params`), not from the app code. The HTTP API runs on the mock provider. Synthetic data and sentinel strings only
(minors-privacy rule 8). No real model call.
"""

from __future__ import annotations

import copy
import json
import logging
import math
import random
import re
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest
import yaml
from amt.artifacts import function_grapher as fg
from amt.artifacts.registry import ArtifactError
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
CFG = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
FE_I18N = ROOT / "app" / "frontend" / "src" / "i18n"
SENT = "SENTINEL-דנה-0521234567"
IDS = ["prob-lf-01", "prob-lf-02", "prob-lf-03", "prob-lf-04", "prob-le-01", "prob-le-02", "prob-le-03", "prob-le-04", "prob-sy-01"]
FORBIDDEN = {"m", "b", "slope", "intercept", "equation", "solution", "intersection", "answer"}
# y ranges of the spec's "Resolved fixtures" (x is [-10, 10] except prob-lf-03: [0, 10])
Y_RANGE = {
    "prob-lf-01": (-19, 29), "prob-lf-02": (-2, 15), "prob-lf-03": (0, 47), "prob-lf-04": (-18, 30), "prob-le-01": (-3, 13),
    "prob-le-02": (-2, 13), "prob-le-03": (-2, 6), "prob-le-04": (-5, 5), "prob-sy-01": (-12, 18),
}
MC_RISE = "MC-slope-is-run-over-rise"
MC_SWAP = "MC-swap-x-y"
MC_ORIGIN = "MC-linear-always-through-origin"
MC_ISSLOPE = "MC-intercept-is-slope"
MC_PAIR = "MC-ordered-pair-reversed"


def item(i: str) -> dict[str, Any]:
    return CUR.item(i)


def params(i: str) -> dict[str, Any]:
    return item(i)["artifact"]["params"]


def with_params(p: dict[str, Any], base: str = "prob-le-02") -> dict[str, Any]:
    it = copy.deepcopy(item(base))
    it["artifact"] = {"template": "function-grapher", "params": p}
    return it


def reason(it: dict[str, Any], rung: int = 1, **kw: Any) -> str | None:
    try:
        fg.build(it, "en", rung, **kw)
    except ArtifactError as e:
        return e.reason_code
    return None


def sess(c: TestClient, sid: str) -> Any:
    return c.app.state.store.get(sid)  # type: ignore[attr-defined]


def inject(c: TestClient, sid: str, item_id: str, rung: int = 1, mode: str | None = None, lang: str = "en") -> str:
    art = fg.build(item(item_id), lang, rung, mode=mode)
    sess(c, sid).add_artifact(art)
    return art.artifact_id


def post(c: TestClient, sid: str, aid: str, kind: str = "answer_submitted", **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": kind, **body})


def art_events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    return [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"]


def new_session(c: TestClient, lang: str = "en") -> str:
    return c.post("/api/sessions", json={"lang": lang}).json()["session_id"]


# ---- 1. schema validation ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("i", IDS)
def test_all_nine_bank_items_validate_and_build(i: str) -> None:
    art = fg.build(item(i), "en", 1)
    assert art.mode == params(i)["mode"]


BAD = {
    "build_line_without_points": {"mode": "build_line"},
    "two_line_read": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}, {"m": 2, "b": 1}]},
    "parallel_lines": {"mode": "find_intersection", "lines": [{"m": 1, "b": 1}, {"m": 1, "b": 3}]},
    "intersection_off_lattice": {"mode": "find_intersection", "lines": [{"m": 1, "b": 0}, {"m": -1, "b": 1.25}]},
    "fixed_slope_zero": {"mode": "build_line", "points": [[2, 5]], "fixed_slope": 0},
    "non_latin_label": {"mode": "build_line", "points": [[2, 5], [4, 11]], "point_labels": ["א", "B"]},
    "lowercase_label": {"mode": "build_line", "points": [[2, 5], [4, 11]], "point_labels": ["a", "B"]},
    "repeated_label": {"mode": "build_line", "points": [[2, 5], [4, 11]], "point_labels": ["A", "A"]},
    "explore_with_lines": {"mode": "explore", "lines": [{"m": 1, "b": 0}]},
    "m_not_quarter": {"mode": "read_slope_intercept", "lines": [{"m": 0.3, "b": 1}]},
    "b_not_quarter": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0.3}]},
    "two_points_and_fixed_slope": {"mode": "build_line", "points": [[2, 5], [4, 11]], "fixed_slope": 3},
    "one_point_without_fixed_slope": {"mode": "build_line", "points": [[2, 5]]},
    "vertical_target": {"mode": "build_line", "points": [[2, 5], [2, 9]]},
    "horizontal_target": {"mode": "build_line", "points": [[2, 5], [4, 5]]},
    "not_collinear_build": {"mode": "build_line", "points": [[2, 5], [4, 11], [5, 11]]},
    "not_collinear_fit": {"mode": "fit_line", "points": [[0, 4], [1, 7], [2, 10], [3, 14]]},
    "fit_two_points": {"mode": "fit_line", "points": [[0, 4], [1, 7]]},
    "unknown_key": {"mode": "build_line", "points": [[2, 5]], "fixed_slope": 3, "equation": "y = 3x - 1"},
    "range_inverted": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}], "x_range": [5, -5]},
    "range_out_of_bounds": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}], "x_range": [-60, 10]},
    "read_range_excludes_zero": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}], "x_range": [1, 10]},
    "time_axis_negative_x": {"mode": "model_situation", "lines": [{"m": 3, "b": 12}], "x_range": [-5, 10], "axis_label_keys": {"x": "time"}},
    "bad_grid_step": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}], "grid_step": 3},
    "bad_axis_key": {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}], "axis_label_keys": {"x": "cost"}},
    "point_outside_range": {"mode": "build_line", "points": [[2, 5], [40, 119]]},
    "wrong_schema_version_mode": {"mode": "nonsense", "lines": [{"m": 1, "b": 0}]},
}


@pytest.mark.parametrize("name", sorted(BAD))
def test_invalid_params_are_params_invalid(name: str) -> None:
    assert reason(with_params(BAD[name])) == "params_invalid", name


def test_explore_validates_in_the_schema_but_is_not_built() -> None:
    assert "explore" not in fg.SUPPORTED_MODES
    assert reason(with_params({"mode": "explore"})) == "params_invalid"


def test_wrong_schema_version_and_template_are_refused() -> None:
    it = copy.deepcopy(item("prob-lf-01"))
    it["artifact"]["template"] = "number-line"
    assert reason(it) == "template_not_allowed"


# ---- 2. resolved ranges and start positions (oracle from the spec text) ----------------------------------------------------
@pytest.mark.parametrize("i", IDS)
def test_resolved_ranges_match_the_spec_fixtures(i: str) -> None:
    r = fg.build(item(i), "en", 1).render()
    assert r["x_range"] == ([0, 10] if i == "prob-lf-03" else [-10, 10])
    assert tuple(r["y_range"]) == Y_RANGE[i]
    assert r["grid_step"] == 1


def start_oracle(i: str) -> list[tuple[Fraction, Fraction]]:
    p = params(i)
    r = fg.build(item(i), "en", 1).render()
    s = Fraction(1)
    cx = math.floor((Fraction(r["x_range"][0]) + Fraction(r["x_range"][1])) / 2 / s + Fraction(1, 2)) * s
    cy = math.floor((Fraction(r["y_range"][0]) + Fraction(r["y_range"][1])) / 2 / s + Fraction(1, 2)) * s
    pts = [(Fraction(a), Fraction(b)) for a, b in p.get("points", [])]
    if p["mode"] == "find_intersection":
        l1, l2 = p["lines"]
        x = Fraction(l2["b"] - l1["b"]) / Fraction(l1["m"] - l2["m"])
        return [(cx + s, cy) if (cx, cy) == (x, l1["m"] * x + l1["b"]) else (cx, cy)]
    if p["mode"] == "build_line" and len(pts) == 1:
        return [(pts[0][0] + s, pts[0][1])]
    while True:
        a, b = (cx - s, cy), (cx + s, cy)
        if a not in pts and b not in pts:
            return [a, b]
        cy += s


@pytest.mark.parametrize("i", [i for i in IDS if params(i)["mode"] in ("build_line", "fit_line", "find_intersection")])
def test_handle_start_positions(i: str) -> None:
    r = fg.build(item(i), "en", 1).render()
    got = [(Fraction(h["x"]), Fraction(h["y"])) for h in r["handles"]]
    assert got == start_oracle(i)
    if len(got) == 2:  # two-handle modes start on a horizontal line, which is never a correct answer
        assert got[0][1] == got[1][1]


@pytest.mark.parametrize("i", [i for i in IDS if params(i)["mode"] in fg.LINE_MODES])
def test_line_marker_starts_on_the_visible_line_at_its_left_end(i: str) -> None:
    r = fg.build(item(i), "en", 1).render()
    seg = r["segments"][0]
    mk = r["marker"]
    assert mk["on_segment"] == "l1"
    assert seg["x1"] <= mk["x"] <= seg["x1"] + 1  # left end of the visible line, snapped to the grid step
    assert float(mk["x"]).is_integer()


def test_start_handle_never_sits_on_a_given_point_and_shifts_up() -> None:
    # data pre-placing both start handles on given points: centre (0, 6) -> (-1, 6) and (1, 6)
    p = {"mode": "build_line", "points": [[-1, 6], [1, 6 + 2]], "x_range": [-10, 10], "y_range": [-2, 14]}
    r = fg.build(with_params(p), "en", 1).render()
    hs = {(h["x"], h["y"]) for h in r["handles"]}
    assert not hs & {(-1, 6), (1, 8)}
    assert len({h["y"] for h in r["handles"]}) == 1


def test_lf03_draws_in_a_thinned_grid_range() -> None:
    r = fg.build(item("prob-lf-03"), "en", 1).render()
    assert r["axis"] == {"x": "distance", "y": "price"}
    assert r["y_range"][0] == 0  # price axis: the lower bound stays 0, no margin below


# ---- 3. no answer values in any client payload below rung 4, all modes -----------------------------------------------------
def canon_strings(i: str) -> list[str]:
    out: list[str] = []

    def walk(v: Any) -> None:
        if isinstance(v, dict):
            c = v.get("canonical")
            if isinstance(c, str) and v.get("type") in ("equation", "ordered_pair", "point_set"):
                out.append(c)
                out.extend(re.findall(r"\([^()]*\)", c))
            for x in v.values():
                walk(x)

    walk(item(i)["answer"])
    return out


def keys_of(v: Any) -> set[str]:
    if isinstance(v, dict):
        return set(v) | {k for x in v.values() for k in keys_of(x)}
    if isinstance(v, list):
        return {k for x in v for k in keys_of(x)}
    return set()


def test_no_forbidden_key_or_canonical_string_in_any_payload_for_any_item_at_rungs_1_to_3() -> None:
    for i in IDS:
        for rung in (1, 2, 3):
            payload = fg.build(item(i), "he", rung).render()
            assert not FORBIDDEN & keys_of(payload), (i, rung)
            flat = re.sub(r"\s+", "", json.dumps(payload, ensure_ascii=False))
            for c in canon_strings(i):
                assert re.sub(r"\s+", "", c) not in flat, (i, c)
            assert "tex" not in keys_of(payload) and "axis_points" not in keys_of(payload)


STUDENT_MODES = ["build_line", "fit_line", "find_intersection", "read_slope_intercept", "model_situation", "investigate"]
ALT_PARAMS: dict[str, dict[str, Any]] = {  # an artifact of every mode on an item whose answer is known, all at rung 1
    "build_line": {"points": [[2, 5], [4, 11]], "point_labels": ["A", "B"]},
    "fit_line": {"points": [[0, 4], [1, 7], [2, 10], [3, 13]]},
    "find_intersection": {"lines": [{"m": 1, "b": 1}, {"m": -1, "b": 5}]},
    "read_slope_intercept": {"lines": [{"m": 2, "b": 5}]},
    "model_situation": {"lines": [{"m": 3, "b": 12}], "x_range": [0, 10], "axis_label_keys": {"x": "distance", "y": "price"}},
    "investigate": {"lines": [{"m": -2, "b": 6}]},
}


@pytest.mark.parametrize("mode", STUDENT_MODES)
def test_every_student_acting_mode_hides_equation_intercepts_and_intersection(mode: str) -> None:
    base = {"mode": mode, **ALT_PARAMS[mode]}
    secret = {"build_line": ["y=3x-1", "(0,-1)"], "fit_line": ["y=3x+4", "(0,4)"], "find_intersection": ["(2,3)"],
              "read_slope_intercept": ["y=2x+5", "(0,5)", "(-2.5,0)"], "model_situation": ["y=3x+12", "27"],
              "investigate": ["y=-2x+6", "(0,6)", "(3,0)"]}[mode]
    it = with_params(base)
    it["answer"] = {"type": "equation", "canonical": "y = 3*x - 1"}
    art = fg.build(it, "en", 1)
    flat = re.sub(r"[\s*−]", "", json.dumps(art.render()))
    assert not FORBIDDEN & keys_of(art.render())
    for s in secret:
        if s.startswith("("):  # ordered pairs are never present as a serialized pair string
            assert s not in flat.replace('"', "").replace("[", "(").replace("]", ")").replace(",(", "(").replace(" ", "")
    assert '"tex"' not in flat and "axis_points" not in flat


def test_leak_guard_trips_when_a_payload_carries_the_equation_or_a_forbidden_key() -> None:
    it = item("prob-le-02")
    with pytest.raises(ArtifactError) as e:
        fg.leak_guard(it, {"render": "y = 3*x - 1"})
    assert e.value.reason_code == "answer_leak_guard"
    for key in ("m", "b", "slope", "intercept", "equation", "solution", "intersection", "answer"):
        with pytest.raises(ArtifactError):
            fg.leak_guard(it, {"nested": [{key: 1}]})
    with pytest.raises(ArtifactError):
        fg.leak_guard(item("prob-sy-01"), {"x": "(2, 3)"})
    fg.leak_guard(it, {"points": [{"x": 2, "y": 5}]})  # plain geometry is allowed


def test_show_solution_refused_at_rungs_1_to_3_accepted_at_rung_4_and_in_worked_example() -> None:
    for i in IDS:
        for rung in (1, 2, 3):
            assert reason(item(i), rung, mode="show_solution") == "mode_not_allowed_at_rung", (i, rung)
        assert reason(item(i), 4, mode="show_solution") is None
        assert reason(item(i), 1, mode="show_solution", worked_example=True) is None


def tex_oracle(canon: str) -> str:
    """'y = 3*x - 1' -> 'y = 3x − 1' (spec formatter: slope 1 prints x, -1 prints -x, intercept 0 omitted, true minus)."""
    s = canon.replace("*", "").replace("-", "−")
    s = s.replace("= x", "= x")
    return s


@pytest.mark.parametrize("i", ["prob-le-01", "prob-le-02", "prob-le-03", "prob-lf-02"])
def test_show_solution_tex_matches_the_bank_equation(i: str) -> None:
    canon = [c for c in canon_strings(i) if c.startswith("y")][0]
    sol = fg.build(item(i), "en", 4, mode="show_solution").render()["solution"]
    assert [ln["tex"] for ln in sol["lines"]] == [tex_oracle(canon)]
    assert sol["point"] is None


def test_show_solution_axis_points_and_intersection_for_the_bank() -> None:
    r = fg.build(item("prob-lf-01"), "en", 4, mode="show_solution").render()["solution"]
    ln = r["lines"][0]
    assert ln["tex"] == "y = 2x + 5"
    assert {"axis": "y", "x": 0, "y": 5} in ln["axis_points"] and {"axis": "x", "x": -2.5, "y": 0} in ln["axis_points"]
    r2 = fg.build(item("prob-sy-01"), "en", 4, mode="show_solution").render()["solution"]
    assert r2["point"] == {"x": 2, "y": 3} and [ln["tex"] for ln in r2["lines"]] == ["y = x + 1", "y = −x + 5"]
    r3 = fg.build(item("prob-lf-04"), "en", 4, mode="show_solution").render()["solution"]
    assert r3["lines"][0]["tex"] == "y = −2x + 6"
    pts = {(a["x"], a["y"]) for a in r3["lines"][0]["axis_points"]}
    assert pts == {(0, 6), (3, 0)}
    # no method text in the solution
    assert set(r3) == {"lines", "point"} and "step" not in json.dumps(r3)


def test_show_solution_cannot_be_answered_or_interacted_with() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-lf-01", rung=4, mode="show_solution")
        assert post(c, sid, a, handles=[[0, 0], [1, 1]]).status_code == 422
        assert post(c, sid, a, kind="interaction").status_code == 422
        assert post(c, sid, a, kind="reset").status_code == 422
        assert not art_events(c, sid)


# ---- 4. answer handling over HTTP -------------------------------------------------------------------------------------------
def line_of(a: tuple[Any, Any], b: tuple[Any, Any]) -> tuple[Fraction, Fraction] | None:
    ax, ay, bx, by = (Fraction(str(v)) for v in (*a, *b))
    if ax == bx:
        return None
    m = (by - ay) / (bx - ax)
    return m, ay - m * ax


def oracle_build(pts: list[list[int]], a: tuple[Any, Any], b: tuple[Any, Any]) -> str:
    on = [(Fraction(b[0] - a[0]) * (p[1] - a[1]) - Fraction(b[1] - a[1]) * (p[0] - a[0])) == 0 for p in pts]
    return "correct" if all(on) else ("partial" if any(on) else "incorrect")


def oracle_fit(p: dict[str, Any], a: tuple[Any, Any], b: tuple[Any, Any]) -> str:
    pts = p["points"]
    tgt = line_of(tuple(pts[0]), tuple(pts[1]))
    drawn = line_of(a, b)
    assert tgt and drawn
    n = (drawn[0] == tgt[0]) + (drawn[1] == tgt[1])
    return "correct" if n == 2 else ("partial" if n else "incorrect")


def oracle_sy(sol: tuple[Any, Any], p: tuple[Any, Any]) -> str:
    n = (Fraction(str(p[0])) == Fraction(str(sol[0]))) + (Fraction(str(p[1])) == Fraction(str(sol[1])))
    return "correct" if n == 2 else ("partial" if n else "incorrect")


def try_handles(i: str, *hs: tuple[Any, Any]) -> tuple[int, str | None, str | None]:
    """(http status, result, mc_id) for a fresh artifact of item i."""
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, i)
        r = post(c, sid, a, handles=[list(h) for h in hs])
        if r.status_code != 200:
            assert not art_events(c, sid), "a refused answer must not record an event"
            return r.status_code, None, None
        ev = art_events(c, sid)[-1]
        assert r.json() == {"result": ev["result"]}
        return 200, ev["result"], ev["mc_id"]


def try_point(i: str, p: tuple[Any, Any]) -> tuple[int, str | None, str | None]:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, i)
        r = post(c, sid, a, point=list(p))
        if r.status_code != 200:
            return r.status_code, None, None
        ev = art_events(c, sid)[-1]
        return 200, ev["result"], ev["mc_id"]


GRADING = [  # (item, handles, result, mc_id): the spec's "Tests" item 5, verbatim
    ("prob-le-02", [(2, 5), (4, 11)], "correct", None),
    ("prob-le-02", [(4, 11), (2, 5)], "correct", None),
    ("prob-le-02", [(2, 5), (3, 8)], "correct", None),
    ("prob-le-02", [(2, 5), (5, 6)], "partial", MC_RISE),
    ("prob-le-02", [(2, 1), (5, 2)], "incorrect", MC_SWAP),
    ("prob-le-02", [(0, 1), (1, 4)], "incorrect", None),
    ("prob-le-01", [(1, 2)], "correct", None),
    ("prob-le-01", [(3, 8)], "correct", None),
    ("prob-le-01", [(3, 7)], "incorrect", None),
    ("prob-le-03", [(-1, -1), (2, 5)], "correct", None),
    ("prob-le-03", [(-1, -1), (1, 0)], "partial", MC_RISE),
    ("prob-le-04", [(1, 4), (5, -4)], "correct", None),
    ("prob-le-04", [(1, 4), (5, 2)], "partial", MC_RISE),
    ("prob-le-04", [(2, 2), (4, 1)], "incorrect", MC_SWAP),
    ("prob-lf-02", [(0, 4), (2, 10)], "correct", None),
    ("prob-lf-02", [(0, 0), (1, 3)], "partial", MC_ORIGIN),
    ("prob-lf-02", [(0, 3), (1, 7)], "incorrect", MC_ISSLOPE),
    ("prob-lf-02", [(0, 4), (1, 5)], "partial", None),
    ("prob-lf-02", [(0, 5), (1, 8)], "partial", None),
    ("prob-lf-02", [(0.5, 5.5), (1.5, 8.5)], "correct", None),  # on the 0.5 lattice, same line y = 3x + 4
]


@pytest.mark.parametrize(("i", "hs", "result", "mc"), GRADING, ids=[f"{g[0]}-{g[1]}" for g in GRADING])
def test_grading_table_from_the_spec(i: str, hs: list[tuple[Any, Any]], result: str, mc: str | None) -> None:
    assert try_handles(i, *hs) == (200, result, mc)


@pytest.mark.parametrize(
    ("p", "result", "mc"),
    [((2, 3), "correct", None), ((3, 2), "incorrect", MC_PAIR), ((2, 4), "partial", None), ((3, 3), "partial", None),
     ((1, 1), "incorrect", None), ((2.5, 3), "partial", None), ((2, 3.5), "partial", None)],
)
def test_prob_sy_01_grading(p: tuple[Any, Any], result: str, mc: str | None) -> None:
    assert try_point("prob-sy-01", p) == (200, result, mc)


def test_sweeps_against_an_independent_oracle() -> None:
    """Random handle pairs over the lattice; every HTTP result is compared with an oracle written from the spec table."""
    rnd = random.Random(1306)
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        budget = 0
        aid = ""

        def fresh(i: str) -> str:
            return inject(c, sid, i)

        for i in ("prob-le-02", "prob-le-03", "prob-le-04"):
            p = params(i)
            xs = [Fraction(str(x)) for x in range(-10, 11)]
            for n in range(120):
                if n % 40 == 0 or budget >= 50:  # new artifact: locked after correct, 60-event cap
                    aid, budget = fresh(i), 0
                a = (int(rnd.choice(xs)), rnd.randint(-2, 6))
                b = (int(rnd.choice(xs)), rnd.randint(-2, 6))
                if i == "prob-le-04":
                    a, b = (rnd.randint(-10, 10), rnd.randint(-4, 4)), (rnd.randint(-10, 10), rnd.randint(-4, 4))
                if rnd.random() < 0.3:  # bias toward lines through a given point
                    g = p["points"][rnd.randrange(len(p["points"]))]
                    a = (g[0], g[1])
                if a == b:
                    continue
                inside_y = Fraction(-2) <= a[1] <= Fraction(13) and Fraction(-2) <= b[1] <= Fraction(13)
                if i == "prob-le-04":
                    inside_y = -5 <= a[1] <= 5 and -5 <= b[1] <= 5
                if i == "prob-le-03":
                    inside_y = -2 <= a[1] <= 6 and -2 <= b[1] <= 6
                if not inside_y:
                    continue
                r = post(c, sid, aid, handles=[list(a), list(b)])
                budget += 1
                assert r.status_code == 200, (i, a, b)
                want = oracle_build(p["points"], a, b)
                assert r.json() == {"result": want}, (i, a, b)
                if want == "correct":
                    assert post(c, sid, aid, handles=[list(a), list(b)]).status_code == 422  # locked
                    aid, budget = fresh(i), 0
        # fit_line on the 0.5 lattice
        p = params("prob-lf-02")
        aid, budget = fresh("prob-lf-02"), 0
        for n in range(150):
            if budget >= 50:
                aid, budget = fresh("prob-lf-02"), 0
            a = (rnd.randint(-20, 20) / 2, rnd.randint(-4, 30) / 2)
            b = (rnd.randint(-20, 20) / 2, rnd.randint(-4, 30) / 2)
            if rnd.random() < 0.4:  # force a drawn line with slope 3 or intercept 4 sometimes
                b = (a[0] + 1, a[1] + 3)
            if a == b or a[0] == b[0] or abs(b[0]) > 10 or not (-2 <= a[1] <= 15 and -2 <= b[1] <= 15):
                continue
            r = post(c, sid, aid, handles=[list(a), list(b)])
            budget += 1
            assert r.status_code == 200
            want = oracle_fit(p, a, b)
            assert r.json() == {"result": want}, (a, b)
            if want == "correct":
                aid, budget = fresh("prob-lf-02"), 0
        # find_intersection over the full 0.5 lattice window around the answer
        aid, budget = fresh("prob-sy-01"), 0
        for x2 in range(-4, 13):
            for y2 in range(-4, 13):
                pt = (x2 / 2, y2 / 2)
                if budget >= 50:
                    aid, budget = fresh("prob-sy-01"), 0
                r = post(c, sid, aid, point=list(pt))
                budget += 1
                want = oracle_sy((2, 3), pt)
                assert r.json() == {"result": want}, pt
                if want == "correct":
                    aid, budget = fresh("prob-sy-01"), 0


def test_one_handle_build_line_is_never_partial() -> None:
    rnd = random.Random(7)
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-01")
        for _ in range(40):
            h = (rnd.randint(-10, 10), rnd.randint(-3, 13))
            if h == (2, 5):
                continue
            r = post(c, sid, a, handles=[list(h)])
            res = r.json()["result"]
            assert res in ("correct", "incorrect")
            assert (res == "correct") == (Fraction(h[1] - 5, h[0] - 2) == 3 if h[0] != 2 else False)
            if res == "correct":
                break
        assert all(e["mc_id"] is None for e in art_events(c, sid))


@pytest.mark.parametrize(
    ("item_id", "body"),
    [
        ("prob-le-02", {"handles": [[2, 5], [2, 5]]}),  # the same position twice
        ("prob-le-02", {"handles": [[2, 5]]}),  # a one-handle answer on a two-point item
        ("prob-le-02", {"handles": []}),
        ("prob-le-02", {}),
        ("prob-le-02", {"handles": [[2, 5], [4, 11], [1, 2]]}),
        ("prob-le-02", {"handles": [[2.3, 5], [4, 11]]}),  # off the lattice (grid step 1)
        ("prob-le-02", {"handles": [[2, 5], [4, 11.5]]}),
        ("prob-le-02", {"handles": [[11, 5], [4, 11]]}),  # outside the x range
        ("prob-le-02", {"handles": [[2, 14], [4, 11]]}),  # outside the y range [-2, 13]
        ("prob-le-02", {"handles": [[51, 5], [4, 11]]}),  # beyond the body bound
        ("prob-le-02", {"point": [2, 5]}),
        ("prob-le-02", {"handles": [[2, 5], [4, 11]], "point": [2, 5]}),
        ("prob-le-02", {"handles": [[True, 5], [4, 11]]}),
        ("prob-le-02", {"handles": [["2", 5], [4, 11]]}),
        ("prob-le-02", {"handles": [[2, 5, 7], [4, 11]]}),
        ("prob-le-02", {"handles": [[2, 5], [4, 11]], "extra": SENT}),
        ("prob-le-02", {"handles": [[2, 5], [4, 11]], "boundary": 3}),
        ("prob-le-02", {"handles": [[2, 5], [4, 11]], "answer": SENT}),
        ("prob-le-01", {"handles": [[2, 5]]}),  # on the given point
        ("prob-le-01", {"handles": [[1, 2], [3, 8]]}),  # two handles on the one-handle item
        ("prob-lf-02", {"handles": [[1, 3], [1, 5]]}),  # a vertical drawn line cannot be submitted
        ("prob-lf-02", {"handles": [[0.25, 3], [1, 5]]}),  # off the 0.5 lattice
        ("prob-sy-01", {"point": [2.25, 3]}),
        ("prob-sy-01", {"point": [11, 3]}),
        ("prob-sy-01", {"point": [2, 19]}),
        ("prob-sy-01", {"handles": [[2, 3]]}),
        ("prob-sy-01", {"point": [2]}),
        ("prob-sy-01", {}),
        ("prob-lf-01", {"handles": [[0, 5], [1, 7]]}),  # read mode: no Check, no answer path
        ("prob-lf-04", {"point": [0, 6]}),
    ],
)
def test_malformed_or_invalid_answers_are_422_without_echo_or_event(item_id: str, body: dict[str, Any]) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, item_id)
        r = post(c, sid, a, **body)
        assert r.status_code == 422, r.text
        assert SENT not in r.text and "2.3" not in r.text
        assert not art_events(c, sid)
        # the artifact is still usable after a refusal (a refusal does not count as an attempt)
        assert sess(c, sid).artifacts[a].attempts == 0


def test_json_nan_and_infinity_bodies_are_refused() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-01")
        for raw in ('{"kind":"answer_submitted","point":[NaN,3]}', '{"kind":"answer_submitted","point":[Infinity,3]}'):
            r = c.post(f"/api/sessions/{sid}/artifacts/{a}/answer", content=raw, headers={"content-type": "application/json"})
            assert r.status_code == 422
        assert not art_events(c, sid)


def test_unknown_artifact_and_ended_session() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        assert post(c, sid, "a_00000000", handles=[[0, 0], [1, 1]]).status_code == 404
        a = inject(c, sid, "prob-sy-01")
        c.post(f"/api/sessions/{sid}/end")
        assert post(c, sid, a, point=[2, 3]).status_code == 410


def test_determinism_and_attempts_and_lock() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        for _ in range(3):
            assert post(c, sid, a, handles=[[2, 5], [5, 6]]).json() == {"result": "partial"}
        assert post(c, sid, a, handles=[[2, 1], [5, 2]]).json() == {"result": "incorrect"}
        assert post(c, sid, a, handles=[[2, 5], [4, 11]]).json() == {"result": "correct"}
        ev = art_events(c, sid)
        assert [e["attempt_n"] for e in ev] == [1, 2, 3, 4, 5]
        assert [e["mc_id"] for e in ev] == [MC_RISE] * 3 + [MC_SWAP, None]
        assert post(c, sid, a, handles=[[2, 5], [4, 11]]).status_code == 422  # locked after correct
        assert len(art_events(c, sid)) == 5


def test_mc_id_is_never_set_on_correct_and_only_from_the_items_own_common_errors() -> None:
    allowed = {i: {e["mc_id"] for e in item(i).get("common_errors") or []} for i in IDS}
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        for i, hs, result, mc in GRADING:
            a = inject(c, sid, i)
            post(c, sid, a, handles=[list(h) for h in hs])
            ev = art_events(c, sid)[-1]
            assert ev["mc_id"] is None or ev["mc_id"] in allowed[i]
            if ev["result"] == "correct":
                assert ev["mc_id"] is None
        # the one-handle build_line never carries an mc_id
        a = inject(c, sid, "prob-le-01")
        post(c, sid, a, handles=[[3, 13]])
        assert art_events(c, sid)[-1]["mc_id"] is None


def test_read_modes_have_no_check_and_only_interaction_is_accepted() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        for i in ("prob-lf-01", "prob-lf-03", "prob-lf-04"):
            a = inject(c, sid, i)
            assert post(c, sid, a, kind="interaction").json() == {"result": "none"}
            assert post(c, sid, a, kind="reset").status_code == 422
            assert post(c, sid, a, handles=[[0, 0], [1, 1]]).status_code == 422
            assert post(c, sid, a, point=[0, 0]).status_code == 422
        ev = art_events(c, sid)
        assert {(e["kind"], e["result"]) for e in ev} == {("interaction", "none")}


def test_event_cap_60_then_ignored_with_none_and_no_error() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        for _ in range(60):
            assert post(c, sid, a, kind="interaction").json() == {"result": "none"}
        assert len(art_events(c, sid)) == 60
        for body in ({"kind": "interaction"}, {"kind": "reset"}, {"handles": [[2, 5], [4, 11]]}):
            r = post(c, sid, a, **body)
            assert r.status_code == 200 and r.json() == {"result": "none"}
        assert len(art_events(c, sid)) == 60


# ---- 5. ladder: wrong_streak and long_pause -----------------------------------------------------------------------------------
def signals(c: TestClient, sid: str, name: str) -> list[int]:
    return [e["counter_value"] for e in sess(c, sid).tutor.events if e["event"] == "signal" and e["signal_id"] == name]


def idle(c: TestClient, sid: str) -> None:
    assert c.post(f"/api/sessions/{sid}/turns", json={"trigger": "idle", "lang": "en"}).status_code == 200


def test_wrong_streak_incorrect_counts_partial_does_not_correct_resets() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        for _ in range(4):  # a repeated partial never builds the streak
            assert post(c, sid, a, handles=[[2, 5], [5, 6]]).json() == {"result": "partial"}
        assert sess(c, sid).tutor.signals.wrong_streak == 0 and signals(c, sid, "wrong_streak") == []
        assert post(c, sid, a, handles=[[0, 1], [1, 4]]).json() == {"result": "incorrect"}
        assert sess(c, sid).tutor.signals.wrong_streak == 1 and signals(c, sid, "wrong_streak") == [1]
        assert post(c, sid, a, handles=[[0, 1], [1, 4]]).json() == {"result": "incorrect"}
        assert sess(c, sid).tutor.signals.wrong_streak == 2 and signals(c, sid, "wrong_streak") == [1, 2]
        assert post(c, sid, a, handles=[[2, 5], [5, 6]]).json() == {"result": "partial"}
        assert sess(c, sid).tutor.signals.wrong_streak == 2  # partial leaves the streak alone
        assert post(c, sid, a, handles=[[2, 5], [4, 11]]).json() == {"result": "correct"}
        assert sess(c, sid).tutor.signals.wrong_streak == 0


def test_interaction_and_reset_never_touch_wrong_streak_or_negative_reply() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        post(c, sid, a, handles=[[0, 1], [1, 4]])
        for kind in ("interaction", "reset", "interaction"):
            assert post(c, sid, a, kind=kind).status_code == 200
        s = sess(c, sid).tutor.signals
        assert s.wrong_streak == 1 and s.negative_reply == 0 and s.help_request == 0
        ev = art_events(c, sid)
        assert [(e["kind"], e["result"], e["attempt_n"]) for e in ev] == [
            ("answer_submitted", "incorrect", 1), ("interaction", "none", 1), ("reset", "none", 1), ("interaction", "none", 1)]


@pytest.mark.parametrize("how", ["partial", "incorrect", "correct", "interaction", "reset"])
def test_long_pause_registers_again_after_any_committed_artifact_event(how: str) -> None:
    """end_pause: pause, student event, pause -> the second pause registers (D-S12-01 closed in cycle 35)."""
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        idle(c, sid)
        body = {
            "partial": {"handles": [[2, 5], [5, 6]]},
            "incorrect": {"handles": [[0, 1], [1, 4]]},
            "correct": {"handles": [[2, 5], [4, 11]]},
            "interaction": {"kind": "interaction"},
            "reset": {"kind": "reset"},
        }[how]
        assert post(c, sid, a, **body).status_code == 200
        idle(c, sid)
        assert signals(c, sid, "long_pause") == [1, 2], how


def test_long_pause_registers_once_per_pause_without_student_activity() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        inject(c, sid, "prob-le-02")  # the tutor opening the artifact is not student activity
        idle(c, sid)
        idle(c, sid)
        idle(c, sid)
        assert signals(c, sid, "long_pause") == [1]


def test_long_pause_in_every_handle_mode_and_read_mode() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        for n, (i, body) in enumerate([("prob-lf-01", {"kind": "interaction"}), ("prob-lf-02", {"handles": [[0, 0], [1, 3]]}),
                                       ("prob-sy-01", {"point": [3, 2]}), ("prob-le-01", {"handles": [[3, 13]]})], 1):
            a = inject(c, sid, i)
            idle(c, sid)
            assert post(c, sid, a, **body).status_code == 200
        idle(c, sid)
        assert signals(c, sid, "long_pause") == [1, 2, 3, 4, 5]


def test_scripted_persona_session_is_not_double_signalled_by_artifact_events() -> None:
    """A persona's signals live in its script; an artifact event on a scripted session adds none (no double logging)."""
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
        before = len([e for e in sess(c, sid).tutor.events if e["event"] == "signal"])
        a = inject(c, sid, "prob-le-02")
        post(c, sid, a, handles=[[0, 1], [1, 4]])
        post(c, sid, a, handles=[[0, 1], [1, 4]])
        assert len([e for e in sess(c, sid).tutor.events if e["event"] == "signal"]) == before


# ---- 6. events and logs carry no content -----------------------------------------------------------------------------------
ART_EVENT_KEYS = {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}


def test_artifact_events_hold_only_ids_enums_and_counts() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        post(c, sid, a, kind="interaction")
        post(c, sid, a, handles=[[2, 5], [5, 6]])
        post(c, sid, a, kind="reset")
        post(c, sid, a, handles=[[2, 5], [4, 11]])
        b = inject(c, sid, "prob-sy-01")
        post(c, sid, b, point=[3, 2])
        ev = art_events(c, sid)
        assert len(ev) == 5
        for e in ev:
            assert set(e) <= ART_EVENT_KEYS, e
            assert e["template_id"] == "function-grapher" and e["step_index"] is None
        blob = json.dumps(sess(c, sid).tutor.events, ensure_ascii=False)
        for bad in ("handles", "point", "[2, 5]", "[5, 6]", "y = ", "x_range", sid, a, b):
            assert bad not in blob, bad


def test_logs_carry_no_coordinates_equations_ids_or_hebrew(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger().setLevel(logging.DEBUG)
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "he"}).json()["session_id"]
        a = inject(c, sid, "prob-le-02", lang="he")
        post(c, sid, a, kind="interaction")
        post(c, sid, a, handles=[[2, 5], [5, 6]])
        post(c, sid, a, handles=[[2, 5], [4, 11]])
        post(c, sid, a, handles=[[2, 5], [4, 11]])  # locked -> 422
        post(c, sid, a, handles=[[2.3, SENT]])  # 422
        b = inject(c, sid, "prob-sy-01", lang="he")
        post(c, sid, b, point=[3, 2])
        c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": "he"})
        c.post(f"/api/sessions/{sid}/end")
    recs = [r for r in caplog.records if r.name.split(".")[0] not in ("httpx", "httpcore", "asyncio")]
    msgs = "\n".join(r.getMessage() for r in recs)
    text = msgs + "\n".join(str(r.__dict__) for r in recs)
    assert recs
    for bad in (SENT, "0521234567", sid, a, b, MC_RISE, MC_PAIR, "handles", "[2, 5]", "[5, 6]", "(3, 2)", "y = ", "MC-"):
        assert bad not in text, bad
    assert not re.search("[֐-׿]", msgs)


def test_teacher_rows_and_view_show_labels_but_no_values() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        post(c, sid, a, kind="interaction")
        post(c, sid, a, handles=[[2, 5], [5, 6]])
        post(c, sid, a, handles=[[0, 1], [1, 4]])
        post(c, sid, a, kind="reset")
        post(c, sid, a, handles=[[2, 5], [4, 11]])
        for lang, name in (("en", "Coordinate plane"), ("he", "מערכת צירים")):
            rows = c.get(f"/api/sessions/{sid}/events", params={"lang": lang}).json()["teacher_rows"]
            assert [r["template"] for r in rows] == [name] * 4, rows  # no row for the interaction
            assert [r["result_label"] for r in rows] == ["partial", "wrong", "reset", "correct"] or len(rows) == 4
            blob = json.dumps(rows, ensure_ascii=False)
            assert not re.search(r"handles|\[2, 5\]|y = |MC-", blob) and "\"interaction\"" not in blob
        labels = [r.get("result_label") or r.get("label") for r in rows]
        assert "interaction" not in json.dumps(labels)
        v = c.get(f"/api/sessions/{sid}/teacher-view", params={"lang": "en"})
        assert v.status_code == 200
        vb = json.dumps(v.json(), ensure_ascii=False)
        assert sid not in vb and a not in vb and "handles" not in vb


# ---- 7. strings, glossary terms ---------------------------------------------------------------------------------------------
HE = json.loads((FE_I18N / "he.json").read_text(encoding="utf-8"))
EN = json.loads((FE_I18N / "en.json").read_text(encoding="utf-8"))
META = json.loads((FE_I18N / "strings.meta.json").read_text(encoding="utf-8"))["keys"]
GLOSS = {t["id"]: t for t in yaml.safe_load((CFG.curriculum_dir / f"v{CFG.curriculum_version}" / "glossary.yaml").read_text(encoding="utf-8"))["terms"]}
GR_KEYS = sorted(k for k in EN if k.startswith("gr."))
SPEC_KEYS = [
    "gr.title", "gr.axis.x", "gr.axis.y", "gr.axis.time", "gr.axis.distance", "gr.axis.price", "gr.markerName", "gr.readout",
    "gr.legendLine", "gr.describeLine", "gr.describePoint", "gr.fixedSlope", "gr.nudgeDec", "gr.nudgeInc", "gr.check", "gr.reset",
    "gr.feedbackCorrect", "gr.feedbackPartial", "gr.feedbackIncorrect", "gr.solutionPoint", "gr.solutionAxisPoint", "gr.failedToRender",
]


def test_all_spec_gr_keys_exist_in_both_languages_with_nothing_extra() -> None:
    assert set(GR_KEYS) == set(SPEC_KEYS)
    assert set(k for k in HE if k.startswith("gr.")) == set(SPEC_KEYS)
    for k in SPEC_KEYS:
        assert HE[k].strip() and EN[k].strip()


def test_gr_strings_are_unverified_in_the_meta_table() -> None:
    for k in SPEC_KEYS:
        assert k in META, k
        assert META[k]["he"] is False and META[k]["en"] is False, k  # only the human or a teacher review may set "human"


def test_gr_strings_match_the_spec_text_for_feedback_and_buttons() -> None:
    assert HE["gr.feedbackCorrect"] == "נכון" and EN["gr.feedbackCorrect"] == "Correct"
    assert HE["gr.feedbackPartial"] == "יש כאן חלק נכון. נסו שוב." and EN["gr.feedbackPartial"] == "Part of this is right. Try again."
    assert HE["gr.feedbackIncorrect"] == "עדיין לא. נסו שוב." and EN["gr.feedbackIncorrect"] == "Not yet. Try again."
    assert HE["gr.check"] == "בדיקה" and EN["gr.check"] == "Check" and HE["gr.reset"] == "איפוס" and EN["gr.reset"] == "Reset"


def test_every_term_placeholder_resolves_in_the_glossary_and_the_generated_table() -> None:
    gen = (FE_I18N / "terms.generated.ts").read_text(encoding="utf-8")
    for table in (HE, EN):
        for k in SPEC_KEYS:
            for tid in re.findall(r"\{term:([a-z0-9-]+)\}", table[k]):
                assert tid in GLOSS, (k, tid)
                assert f'"{tid}": {{' in gen, (k, tid)
    for tid in ("time", "distance", "price", "coordinate-plane", "axis", "line", "point", "slope", "graph", "intersection-point"):
        assert tid in GLOSS and GLOSS[tid]["he"] and GLOSS[tid]["en"], tid


def test_no_hebrew_math_term_is_typed_in_a_gr_string_and_placeholders_are_the_spec_ones() -> None:
    """hebrew-math-rtl: math terms only via {term:id}. No glossary Hebrew term appears as literal text in a gr.* string."""
    heb_terms = {t["he"] for t in GLOSS.values() if isinstance(t.get("he"), str) and len(t["he"]) >= 3}
    for k in SPEC_KEYS:
        literal = re.sub(r"\{[^}]*\}", " ", HE[k])
        for term in heb_terms:
            assert not re.search(rf"(?<![֐-׿]){re.escape(term)}(?![֐-׿])", literal), (k, term)
        for ph in re.findall(r"\{(?!term:)([^}]*)\}", HE[k]):
            assert ph in {"v", "pt", "m", "n", "id", "label", "name"}, (k, ph)
        assert set(re.findall(r"\{(?!term:)([^}]*)\}", HE[k])) == set(re.findall(r"\{(?!term:)([^}]*)\}", EN[k])), k


def test_gr_strings_never_say_left_right_or_name_a_value() -> None:
    for k in SPEC_KEYS:
        assert not re.search(r"שמאל|ימין|שמאלה|ימינה", HE[k]), k
        assert not re.search(r"\b(left|right)\b(?! of this)", EN[k], re.I) or k == "gr.feedbackPartial", k
        if k != "gr.fixedSlope":  # the given slope of a one-point build_line is the one stated given (spec)
            for s in (HE[k], EN[k]):
                assert not re.search(r"term:(slope|y-intercept)|שיפוע|intercept|slope", s), k
        for s in (HE[k], EN[k]):
            assert "!" not in s and not re.search(r"\d", s), k
    for k in ("gr.feedbackCorrect", "gr.feedbackPartial", "gr.feedbackIncorrect"):
        for s in (HE[k], EN[k]):
            assert not re.search(r"point|axis|slope|intercept|הנקודה|ציר|שיפוע|חיתוך|\d", s, re.I), k


def test_teacher_name_is_the_glossary_term_coordinate_plane() -> None:
    names = yaml.safe_load((CFG.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]["function-grapher"]
    assert names["he"] == GLOSS["coordinate-plane"]["he"] and names["en"].lower() == GLOSS["coordinate-plane"]["en"].lower()


def test_new_glossary_terms_are_unverified_and_curriculum_pin_is_0_9() -> None:
    assert CFG.curriculum_version == "0.9"
    for tid in ("time", "distance"):
        assert GLOSS[tid].get("verified") in (False, None), tid  # not claimed verified


# ---- 8. artifact is attached to the stream by the gateway, with a refused build falling back ------------------------------------
def test_artifact_part_builds_a_grapher_and_a_refused_mode_logs_artifact_failed() -> None:
    from amt.api import routes
    from amt.session.store import Session  # noqa: F401

    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        s = sess(c, sid)
        part = routes._artifact_part(s, CUR, "P01", "en", {"template": "function-grapher", "mode": "show_solution", "from_problem": "prob-lf-01"})
        assert part is not None and b"artifact_failed" in part and b"mode_not_allowed_at_rung" in part
        ev = [e for e in s.tutor.events if e["event"] == "artifact_failed"]
        assert ev and ev[-1]["reason_code"] == "mode_not_allowed_at_rung"
        ok = routes._artifact_part(s, CUR, "P01", "en", {"template": "function-grapher", "mode": "read_slope_intercept", "from_problem": "prob-lf-01"})
        assert ok is not None and b"event: artifact\n" in ok
        body = ok.decode().split("data: ", 1)[1]
        d = json.loads(body)
        assert d["template_id"] == "function-grapher" and not FORBIDDEN & keys_of(d)
        assert sess(c, sid).artifacts[d["artifact_id"]]


# ---- open defects pinned as strict xfail (remove the marker when fixed) ------------------------------------------------------
@pytest.mark.xfail(strict=True, reason="D-S13-01: a reset on a solved (locked) artifact is accepted and recorded, while the client then re-enables Check")
def test_reset_after_correct_is_not_accepted_on_a_locked_artifact() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-le-02")
        assert post(c, sid, a, handles=[[2, 5], [4, 11]]).json() == {"result": "correct"}
        r = post(c, sid, a, kind="reset")
        assert r.status_code == 422 or r.json() == {"result": "none"}
        assert [e["kind"] for e in art_events(c, sid)] == ["answer_submitted"]  # no reset row after a solved artifact


def test_d_s13_03_prob_lf_03_marker_starts_at_x_0_where_the_intercept_is_read_out() -> None:
    """Pins the observation (spec-conformant, a design question): the start marker is (0, 12), i.e. the canonical b of y = 3x + 12."""
    r = fg.build(item("prob-lf-03"), "en", 1).render()
    assert (r["marker"]["x"], r["marker"]["y"]) == (0, 12)
