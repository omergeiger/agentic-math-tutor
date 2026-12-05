"""function-grapher, server side (slice 13): constraints, resolved ranges, start positions, the grading table with mc_id
matching, leak guard, rung gating, answer endpoint, ladder effects and privacy. Mock provider only, synthetic data only."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.artifacts import function_grapher as fg
from amt.artifacts.registry import ArtifactError, manifest, schema
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.session.store import Session

BASE = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(BASE.curriculum_dir, BASE.curriculum_version)
ALLOW = CUR.event_allow_list
IDS = (
    "prob-lf-01",
    "prob-lf-02",
    "prob-lf-03",
    "prob-lf-04",
    "prob-le-01",
    "prob-le-02",
    "prob-le-03",
    "prob-le-04",
    "prob-sy-01",
)


def make(item_id: str, rung: int = 1, **kw: Any) -> fg.FunctionGrapherArtifact:
    return fg.build(CUR.item(item_id), "en", rung, **kw)


def item_with(params: dict[str, Any], base: str = "prob-le-02", **extra: Any) -> dict[str, Any]:
    item = copy.deepcopy(CUR.item(base))
    item["artifact"] = {"template": "function-grapher", "params": params}
    item.update(extra)
    return item


def submit(
    art: fg.FunctionGrapherArtifact, *handles: tuple[Any, Any], point: tuple[Any, Any] | None = None
) -> tuple[str, str | None]:
    result, event = art.submit(ALLOW, handles=list(handles) if point is None else None, point=point)
    return result, event["mc_id"]


# -- schema, manifest and the bank ------------------------------------------------------------------------------------------


def test_manifest_and_schema_exist() -> None:
    assert "function-grapher" in manifest() and schema("function-grapher")["$id"] == "function-grapher"
    assert manifest()["function-grapher"]["events"] == ["interaction", "answer_submitted", "reset"]


def test_all_nine_bank_items_validate_and_build() -> None:
    n = 0
    for item in CUR._bank.values():
        if (item.get("artifact") or {}).get("template") != "function-grapher":
            continue
        n += 1
        fg.resolve_geometry(fg.resolve_params(item))
    assert n == 9
    for i in IDS:
        make(i)


RANGES = {
    "prob-lf-01": [-19, 29],
    "prob-lf-02": [-2, 15],
    "prob-lf-03": [0, 47],
    "prob-lf-04": [-18, 30],
    "prob-le-01": [-3, 13],
    "prob-le-02": [-2, 13],
    "prob-le-03": [-2, 6],
    "prob-le-04": [-5, 5],
    "prob-sy-01": [-12, 18],
}


@pytest.mark.parametrize("item_id", IDS)
def test_resolved_ranges_match_the_spec_fixtures(item_id: str) -> None:
    r = make(item_id).render()
    assert r["y_range"] == RANGES[item_id]
    assert r["x_range"] == ([0, 10] if item_id == "prob-lf-03" else [-10, 10])


def test_start_positions_are_deterministic() -> None:
    assert make("prob-lf-02").render()["handles"] == [
        {"id": "h1", "x": -1, "y": 8},
        {"id": "h2", "x": 1, "y": 8},
    ]  # (1, 7) is data: both shift up
    assert make("prob-le-02").render()["handles"][0] == {"id": "h1", "x": -1, "y": 6}
    assert make("prob-le-01").render()["handles"] == [
        {"id": "h1", "x": 3, "y": 5}
    ]  # the given point plus (s, 0)
    assert make("prob-sy-01").render()["handles"] == [{"id": "h1", "x": 0, "y": 3}]
    assert make("prob-lf-01").render()["marker"] == {"id": "m1", "x": -10, "y": -15, "on_segment": "l1"}
    assert make("prob-lf-03").render()["marker"] == {
        "id": "m1",
        "x": 1,
        "y": 15,
        "on_segment": "l1",
    }  # D-S13-03
    assert make("prob-lf-03").render()["axis"] == {"x": "distance", "y": "price"}


def test_snap_lattice_per_mode_and_no_forbidden_keys() -> None:
    assert make("prob-le-02").render()["snap"] == 1
    assert make("prob-lf-02").render()["snap"] == 0.5
    assert make("prob-sy-01").render()["snap"] == 0.5
    for i in IDS:
        assert not fg.FORBIDDEN_KEYS & set(fg._keys(make(i).render()))


def test_start_handle_on_a_given_point_shifts_up() -> None:
    item = item_with(
        {"mode": "build_line", "points": [[1, 0], [3, 4]], "x_range": [-5, 5], "y_range": [-5, 5]}
    )
    h = fg.build(item, "en", 1).render()["handles"]
    # centre is (0, 0): H2 = (1, 0) is on the given point, so both move up to y = 1
    assert [(x["x"], x["y"]) for x in h] == [(-1, 1), (1, 1)]


@pytest.mark.parametrize(
    "params",
    [
        {"mode": "build_line", "points": [[2, 5], [4, 11]], "fixed_slope": 3},
        {"mode": "build_line", "points": [[2, 5]]},  # one point needs fixed_slope
        {"mode": "build_line", "points": [[2, 5], [2, 9]]},  # vertical
        {"mode": "build_line", "points": [[2, 5], [4, 5]]},  # horizontal
        {"mode": "build_line", "points": [[0, 0], [1, 1], [2, 5]]},  # not collinear
        {"mode": "build_line", "points": [[0, 0], [1, 1], [2, 2], [3, 3]]},  # more than 3
        {"mode": "build_line"},  # no points
        {"mode": "fit_line", "points": [[0, 0], [1, 1]]},  # fewer than 3
        {"mode": "fit_line", "points": [[0, 0], [1, 1], [2, 2.5]]},  # not exactly collinear
        {"mode": "fit_line", "points": [[0, 0], [1, 1], [2, 2]], "fixed_slope": 1},
        {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}, {"m": 2, "b": 0}]},
        {"mode": "read_slope_intercept", "lines": [{"m": 0.3, "b": 0}]},  # not a multiple of 0.25
        {"mode": "read_slope_intercept", "lines": [{"m": 1, "b": 0}], "x_range": [1, 10]},  # axis not visible
        {
            "mode": "model_situation",
            "lines": [{"m": 1, "b": 0}],
            "x_range": [-2, 5],
            "axis_label_keys": {"x": "time"},
        },
        {"mode": "find_intersection", "lines": [{"m": 1, "b": 0}, {"m": 1, "b": 2}]},  # parallel
        {
            "mode": "find_intersection",
            "lines": [{"m": 1, "b": 0}, {"m": 2, "b": -8}],
            "grid_step": 1,
            "x_range": [-3, 3],
        },
        {"mode": "explore", "lines": [{"m": 1, "b": 0}]},
        {"mode": "explore"},  # valid schema, but not built in slice 13
        {"mode": "fit_line", "points": [[0, 0], [1, 1], [2, 2]], "point_labels": ["A", "A"]},
        {"mode": "fit_line", "points": [[0, 0], [1, 1], [2, 2]], "point_labels": ["א"]},
        {"mode": "fit_line", "points": [[0, 0], [1, 1], [2, 2]], "fixed_slope": 0},
        {"mode": "build_line", "points": [[0, 0], [1, 1]], "x_range": [5, 5]},
    ],
)
def test_invalid_params_are_params_invalid(params: dict[str, Any]) -> None:
    with pytest.raises(ArtifactError) as e:
        fg.build(item_with(params), "en", 1)
    assert e.value.reason_code == "params_invalid"


def test_horizontal_and_vertical_fixed_slope_zero_rejected_by_schema() -> None:
    with pytest.raises(ArtifactError):
        fg.resolve_params(item_with({"mode": "build_line", "points": [[2, 5]], "fixed_slope": 0}))


def test_intersection_off_the_lattice_is_rejected() -> None:
    # x = 1/3 is not on the 0.5 lattice
    item = item_with({"mode": "find_intersection", "lines": [{"m": 1, "b": 0}, {"m": -2, "b": 1}]})
    with pytest.raises(ArtifactError):
        fg.build(item, "en", 1)


def test_grid_thinning_is_a_client_concern_but_the_range_is_reported() -> None:
    r = make("prob-lf-03").render()
    assert r["y_range"][1] - r["y_range"][0] == 47 and r["grid_step"] == 1


# -- the grading table (spec Tests 5), exact ----------------------------------------------------------------------------------
LE02 = "prob-le-02"


@pytest.mark.parametrize(
    ("item_id", "handles", "expected"),
    [
        (LE02, ((2, 5), (4, 11)), ("correct", None)),
        (LE02, ((4, 11), (2, 5)), ("correct", None)),
        (LE02, ((2, 5), (3, 8)), ("correct", None)),
        (LE02, ((2, 5), (5, 6)), ("partial", "MC-slope-is-run-over-rise")),
        (LE02, ((2, 1), (5, 2)), ("incorrect", "MC-swap-x-y")),
        (LE02, ((0, 1), (1, 4)), ("incorrect", None)),
        ("prob-le-03", ((-1, -1), (1, 0)), ("partial", "MC-slope-is-run-over-rise")),
        ("prob-le-04", ((1, 4), (5, 2)), ("partial", "MC-slope-is-run-over-rise")),
        ("prob-le-04", ((2, 2), (4, 1)), ("incorrect", "MC-swap-x-y")),
        ("prob-lf-02", ((0, 4), (2, 10)), ("correct", None)),
        ("prob-lf-02", ((0, 0), (1, 3)), ("partial", "MC-linear-always-through-origin")),
        ("prob-lf-02", ((0, 3), (1, 7)), ("incorrect", "MC-intercept-is-slope")),
        ("prob-lf-02", ((0, 4), (1, 5)), ("partial", None)),
        ("prob-lf-02", ((0, 5), (1, 8)), ("partial", None)),
        ("prob-le-01", ((1, 2),), ("correct", None)),
        ("prob-le-01", ((3, 8),), ("correct", None)),
        ("prob-le-01", ((3, 7),), ("incorrect", None)),
        ("prob-le-01", ((2, 9),), ("incorrect", None)),  # vertical through the point
    ],
)
def test_grading_table(item_id: str, handles: tuple[Any, ...], expected: tuple[str, str | None]) -> None:
    assert submit(make(item_id), *handles) == expected


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((2, 3), ("correct", None)),
        ((3, 2), ("incorrect", "MC-ordered-pair-reversed")),
        ((2, 4), ("partial", None)),
        ((3, 3), ("partial", None)),
        ((1, 1), ("incorrect", None)),
        ((2.5, 3), ("partial", None)),
    ],
)
def test_find_intersection_grading(point: tuple[Any, Any], expected: tuple[str, str | None]) -> None:
    assert submit(make("prob-sy-01"), point=point) == expected


@pytest.mark.parametrize(
    ("item_id", "handles"),
    [
        (LE02, ((2, 5), (2, 5))),  # same position
        (LE02, ((2, 5),)),  # wrong number of handles
        (LE02, ((2, 5), (3, 8), (4, 11))),
        (LE02, ((2, 5), (4, 99))),  # outside the range
        (LE02, ((2, 5), (4.5, 11))),  # off the lattice (snap 1)
        (LE02, ((2, 5), (4.0000001, 11))),
        ("prob-le-01", ((2, 5),)),  # the handle on the given point
        ("prob-le-01", ((1, 2), (3, 8))),  # two handles on a one-handle item
        ("prob-lf-02", ((1, 3), (1, 5))),  # vertical fit
    ],
)
def test_bad_submissions_are_422_style_errors_and_no_event(item_id: str, handles: tuple[Any, ...]) -> None:
    art = make(item_id)
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, handles=list(handles))
    assert art.attempts == 0 and not art.locked


def test_one_handle_item_refuses_two_point_variant_and_find_intersection_needs_a_point() -> None:
    with pytest.raises(ArtifactError):
        make("prob-sy-01").submit(ALLOW, handles=[(2, 3)])
    with pytest.raises(ArtifactError):
        make("prob-sy-01").submit(ALLOW, point=(100, 3))
    with pytest.raises(ArtifactError):
        make("prob-lf-01").submit(ALLOW, handles=[(1, 1), (2, 2)])  # a read mode has no Check


def test_no_mc_id_on_correct_partial_never_for_one_handle_and_determinism() -> None:
    art = make(LE02)
    r1 = submit(art, (2, 5), (5, 6))
    r2 = submit(art, (2, 5), (5, 6))
    assert r1 == r2 == ("partial", "MC-slope-is-run-over-rise")
    assert submit(art, (2, 5), (4, 11))[1] is None
    # a one-handle item never yields partial or an mc_id
    one = make("prob-le-01")
    assert submit(one, (3, 7)) == ("incorrect", None)


def test_correct_locks_the_artifact() -> None:
    art = make(LE02)
    submit(art, (2, 5), (4, 11))
    with pytest.raises(ArtifactError):
        submit(art, (2, 5), (4, 11))


# -- parsers ----------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("text", "line"),
    [
        ("y = 3*x + 4", fg.Line(Fraction(3), Fraction(4))),
        ("y = x/3 + 13/3", fg.Line(Fraction(1, 3), Fraction(13, 3))),
        ("y = -x/2 + 9/2", fg.Line(Fraction(-1, 2), Fraction(9, 2))),
        ("y = 3*x", fg.Line(Fraction(3), Fraction(0))),
        ("y = 3*x - 13", fg.Line(Fraction(3), Fraction(-13))),
        ("y = x/2 − 1/2", fg.Line(Fraction(1, 2), Fraction(-1, 2))),
        ("y = 2.5x + 1", fg.Line(Fraction(5, 2), Fraction(1))),
    ],
)
def test_parse_line(text: str, line: fg.Line) -> None:
    assert fg.parse_line(text) == line


@pytest.mark.parametrize(
    "text", ["x = 2", "(3, 2)", "y = ", "y = x/0", "y = 3*x +", "no", "y = x^2", "y = 3*x + * 2"]
)
def test_parse_line_ignores_everything_else(text: str) -> None:
    assert fg.parse_line(text) is None


def test_parse_pair() -> None:
    assert fg.parse_pair("(3, 2)") == (3, 2)
    assert fg.parse_pair("(7/2, -3)") == (Fraction(7, 2), -3)
    assert fg.parse_pair("x = 2") is None and fg.parse_pair("(1/0, 2)") is None


# -- show_solution and rung gating ------------------------------------------------------------------------------------------------
def test_show_solution_is_refused_at_rungs_1_to_3_and_allowed_at_4_and_in_worked_example() -> None:
    for rung in (1, 2, 3):
        with pytest.raises(ArtifactError) as e:
            make("prob-lf-01", rung, mode="show_solution")
        assert e.value.reason_code == "mode_not_allowed_at_rung"
    assert make("prob-lf-01", 4, mode="show_solution").mode == "show_solution"
    assert make("prob-lf-01", 1, mode="show_solution", worked_example=True).mode == "show_solution"


def test_show_solution_render_has_tex_axis_points_and_the_intersection() -> None:
    sol = make("prob-lf-01", 4, mode="show_solution").render()["solution"]
    ln = sol["lines"][0]
    assert ln["tex"] == "y = 2x + 5" and ln["id"] == "l1" and sol["point"] is None
    assert {"axis": "y", "x": 0, "y": 5} in ln["axis_points"] and {"axis": "x", "x": -2.5, "y": 0} in ln[
        "axis_points"
    ]
    sy = make("prob-sy-01", 4, mode="show_solution").render()["solution"]
    assert sy["point"] == {"x": 2, "y": 3} and [x["tex"] for x in sy["lines"]] == ["y = x + 1", "y = −x + 5"]
    # derived from points (and from a fixed slope)
    assert make("prob-le-02", 4, mode="show_solution").render()["solution"]["lines"][0]["tex"] == "y = 3x − 1"
    assert make("prob-le-01", 4, mode="show_solution").render()["solution"]["lines"][0]["tex"] == "y = 3x − 1"
    assert (
        make("prob-lf-03", 4, mode="show_solution").render()["solution"]["lines"][0]["tex"] == "y = 3x + 12"
    )


@pytest.mark.parametrize(
    ("line", "tex"),
    [
        (fg.Line(Fraction(1), Fraction(0)), "y = x"),
        (fg.Line(Fraction(-1), Fraction(0)), "y = −x"),
        (fg.Line(Fraction(1, 2), Fraction(-3, 2)), "y = \\frac{1}{2}x − \\frac{3}{2}"),
        (fg.Line(Fraction(-3, 4), Fraction(2)), "y = −\\frac{3}{4}x + 2"),
    ],
)
def test_format_tex(line: fg.Line, tex: str) -> None:
    assert fg.format_tex(line) == tex


def test_show_solution_cannot_be_answered() -> None:
    art = make("prob-lf-01", 4, mode="show_solution")
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, handles=[(1, 1), (2, 2)])
    with pytest.raises(ArtifactError):
        art.interaction(ALLOW)


# -- leak guard -------------------------------------------------------------------------------------------------------------------
def test_leak_guard_blocks_forbidden_keys_and_canonical_strings() -> None:
    item = CUR.item("prob-le-02")
    with pytest.raises(ArtifactError) as e:
        fg.leak_guard(item, {"x": {"slope": 3}})
    assert e.value.reason_code == "answer_leak_guard"
    with pytest.raises(ArtifactError):
        fg.leak_guard(item, {"caption": "y=3*x - 1"})
    with pytest.raises(ArtifactError):
        fg.leak_guard(CUR.item("prob-sy-01"), {"caption": "the point (2, 3) here"})
    with pytest.raises(ArtifactError):
        fg.leak_guard(CUR.item("prob-lf-04"), {"caption": "{(0, 6), (3, 0)} and (3, 0)"})
    fg.leak_guard(item, {"slope_hint": 1, "range": [2, 3]})  # bare numbers and similar keys are fine


def test_the_leak_guard_runs_on_every_student_acting_build() -> None:
    """A bank item whose canonical answer text equals a payload string is refused; the real payloads never contain one."""
    for i in IDS:
        payload = make(i).render()
        fg.leak_guard(CUR.item(i), payload)
        text = json.dumps(payload)
        for canon in fg._canonicals(CUR.item(i).get("answer")):
            assert canon not in text


# -- events, privacy -------------------------------------------------------------------------------------------------------------
def test_events_hold_only_coded_fields_and_never_a_coordinate() -> None:
    art = make(LE02)
    ev = art.interaction(ALLOW)
    assert ev == {
        "event": "artifact_event",
        "template_id": "function-grapher",
        "kind": "interaction",
        "result": "none",
        "attempt_n": 0,
        "step_index": None,
        "mc_id": None,
    }
    _, ans = art.submit(ALLOW, handles=[(2, 5), (5, 6)])
    assert set(ans) == set(ev) and "handles" not in json.dumps(ans) and ans["attempt_n"] == 1
    assert art.reset(ALLOW)["result"] == "none"
    assert "handles" not in repr(art) and "mc_" not in repr(art)


def test_event_cap_is_60_per_artifact() -> None:
    art = make(LE02)
    for _ in range(60):
        assert not art.over_cap
        art.interaction(ALLOW)
    assert art.over_cap


READ_ITEMS = ("prob-lf-01", "prob-lf-03", "prob-lf-04")


@pytest.mark.parametrize("item_id", READ_ITEMS)
def test_read_mode_start_is_on_neither_axis(item_id: str) -> None:
    """D-S13-03: a start position must never display a value the student is asked to read (an intercept)."""
    m = make(item_id).render()["marker"]
    assert m["x"] != 0 and m["y"] != 0


@pytest.mark.parametrize(
    "line", [{"m": 2, "b": 4}, {"m": -2, "b": 6}, {"m": 1, "b": 0}, {"m": 3, "b": 12}, {"m": 0.5, "b": -1}]
)
def test_read_mode_start_property_over_synthetic_lines(line: dict[str, Any]) -> None:
    for mode in ("read_slope_intercept", "investigate"):
        art = fg.build(item_with({"mode": mode, "lines": [line]}), "en", 1)
        m = art.render()["marker"]
        assert m["x"] != 0 and m["y"] != 0


def test_reset_is_refused_on_a_solved_locked_artifact() -> None:
    """D-S13-01: after a correct answer the artifact is locked, so a reset is refused and no event is created."""
    art = make(LE02)
    assert art.submit(ALLOW, handles=[(2, 5), (4, 11)])[0] == "correct"
    with pytest.raises(ArtifactError):
        art.reset(ALLOW)
    assert art.events == 1
    other = make(LE02)
    assert other.submit(ALLOW, handles=[(2, 5), (5, 6)])[0] == "partial"
    assert other.reset(ALLOW)["kind"] == "reset"  # unsolved: a reset is still fine


def test_reset_only_in_handle_modes() -> None:
    with pytest.raises(ArtifactError):
        make("prob-lf-01").reset(ALLOW)
    assert make("prob-lf-01").interaction(ALLOW)["kind"] == "interaction"


# -- HTTP: the answer endpoint and the ladder -------------------------------------------------------------------------------------
def _session(c: TestClient, sid: str) -> Session:
    s: Session | None = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert s is not None
    return s


def _free(item_id: str = LE02) -> tuple[TestClient, str, str]:
    c = TestClient(create_app(BASE))
    sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    art = make(item_id)
    _session(c, sid).add_artifact(art)
    return c, sid, art.artifact_id


def _post(c: TestClient, sid: str, aid: str, **body: Any) -> Any:
    return c.post(
        f"/api/sessions/{sid}/artifacts/{aid}/answer",
        json={"kind": body.pop("kind", "answer_submitted"), **body},
    )


def _signals(c: TestClient, sid: str) -> list[tuple[str, int]]:
    return [
        (e["signal_id"], e["counter_value"]) for e in _session(c, sid).tutor.events if e["event"] == "signal"
    ]


def test_answer_endpoint_results_and_stored_event() -> None:
    c, sid, aid = _free()
    r = _post(c, sid, aid, handles=[[2, 5], [5, 6]])
    assert r.status_code == 200 and r.json() == {"result": "partial"}
    ev = [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"][-1]
    assert (ev["result"], ev["mc_id"], ev["template_id"]) == (
        "partial",
        "MC-slope-is-run-over-rise",
        "function-grapher",
    )
    assert "5" not in json.dumps({k: v for k, v in ev.items() if k not in ("attempt_n",)})
    assert _post(c, sid, aid, handles=[[2, 5], [4, 11]]).json() == {"result": "correct"}


def test_interaction_and_reset_return_none_and_reset_and_feed_no_signal() -> None:
    c, sid, aid = _free()
    assert _post(c, sid, aid, kind="interaction").json() == {"result": "none"}
    assert _post(c, sid, aid, kind="reset").json() == {"result": "reset"}
    assert _signals(c, sid) == []
    kinds = [
        (e["kind"], e["result"]) for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"
    ]
    assert kinds == [("interaction", "none"), ("reset", "none")]


def test_interaction_is_refused_on_other_templates() -> None:
    from amt.artifacts import number_line as nl

    c, sid, _ = _free()
    nline = nl.build(CUR.item("prob-ie-02"), "en", 1, mode="mark_solution")
    _session(c, sid).add_artifact(nline)
    assert _post(c, sid, nline.artifact_id, kind="interaction").status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"handles": [[2, 5], [4, 99]]},
        {"handles": [[2, 5], [4, 11], [5, 14]]},
        {"handles": [[2, 5], [4, "11"]]},
        {"handles": [[2, 5], [4, True]]},
        {"handles": [[2, 5], [4.5, 11]]},
        {"handles": [[2, 5], [2, 5]]},
        {"point": [2, 3]},  # a point on a handle item
        {"handles": [[2, 5], [4, 11]], "boundary": 1},
        {"handles": [[2, 5], [4, 11]], "option_id": "o_abcdef"},
        {"handles": [[2, 5], [4, 11]], "direction": "larger"},
        {"handles": [[2, 5], [4, 11]], "extra": 1},
    ],
)
def test_malformed_bodies_are_422_and_leave_no_event(body: dict[str, Any]) -> None:
    c, sid, aid = _free()
    r = _post(c, sid, aid, **body)
    assert r.status_code == 422 and "99" not in r.text
    assert not [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"]


def test_events_past_the_cap_are_ignored_without_error() -> None:
    c, sid, aid = _free()
    for _ in range(60):
        _post(c, sid, aid, kind="interaction")
    r = _post(c, sid, aid, kind="interaction")
    assert r.status_code == 200 and r.json() == {"result": "none"}
    r = _post(c, sid, aid, handles=[[2, 5], [4, 11]])
    assert r.json() == {"result": "none"}
    assert len([e for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"]) == 60


def test_partial_does_not_advance_wrong_streak_incorrect_does_correct_resets() -> None:
    c, sid, aid = _free()
    _post(c, sid, aid, handles=[[2, 5], [5, 6]])  # partial
    assert _signals(c, sid) == []
    _post(c, sid, aid, handles=[[0, 1], [1, 4]])  # incorrect
    assert _signals(c, sid) == [("wrong_streak", 1)]
    _post(c, sid, aid, handles=[[2, 5], [4, 11]])  # correct
    assert _session(c, sid).tutor.signals.wrong_streak == 0


def test_interaction_resets_long_pause_but_opening_the_artifact_does_not() -> None:
    c, sid, aid = _free()
    idle = {"trigger": "idle", "lang": "en"}
    c.post(f"/api/sessions/{sid}/turns", json=idle)
    c.post(f"/api/sessions/{sid}/turns", json=idle)  # still the same pause: not registered twice
    assert _signals(c, sid) == [("long_pause", 1)]
    _post(c, sid, aid, kind="interaction")
    c.post(f"/api/sessions/{sid}/turns", json=idle)
    assert _signals(c, sid) == [("long_pause", 1), ("long_pause", 2)]


def test_a_scripted_wrong_answer_then_show_solution_at_rung_1_is_refused_and_logged() -> None:
    from amt.api.routes import _artifact_part

    c, sid, aid = _free()
    _post(c, sid, aid, handles=[[0, 1], [1, 4]])
    s = _session(c, sid)
    part = _artifact_part(
        s, CUR, "P01", "en", {"template": "function-grapher", "mode": "show_solution", "from_problem": LE02}
    )
    assert part is not None and b"mode_not_allowed_at_rung" in part
    failed = [e for e in s.tutor.events if e["event"] == "artifact_failed"]
    assert [(e["template_id"], e["reason_code"]) for e in failed] == [
        ("function-grapher", "mode_not_allowed_at_rung")
    ]


def test_artifact_part_streams_a_function_grapher_and_skips_explore() -> None:
    from amt.api.routes import _artifact_part

    c, sid, _ = _free()
    s = _session(c, sid)
    part = _artifact_part(s, CUR, "P01", "en", {"template": "function-grapher", "from_problem": "prob-le-02"})
    assert part is not None and part.startswith(b"event: artifact\n")
    payload = json.loads(part.split(b"data: ", 1)[1])
    assert payload["template_id"] == "function-grapher" and payload["mode"] == "build_line"
    assert payload["artifact_id"] in s.artifacts
    assert (
        _artifact_part(
            s,
            CUR,
            "P01",
            "en",
            {"template": "function-grapher", "mode": "explore", "from_problem": "prob-le-02"},
        )
        is None
    )


def test_teacher_name_matches_the_glossary_term() -> None:
    names = yaml.safe_load((BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    assert names["function-grapher"]["he"] == CUR.term("coordinate-plane", "he")
    assert names["function-grapher"]["en"].lower() == CUR.term("coordinate-plane", "en").lower()


def test_a_non_finite_coordinate_is_422() -> None:
    c, sid, aid = _free()
    r = c.post(
        f"/api/sessions/{sid}/artifacts/{aid}/answer",
        content='{"kind": "answer_submitted", "handles": [[2, 5], [4, 1e999]]}',
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422
