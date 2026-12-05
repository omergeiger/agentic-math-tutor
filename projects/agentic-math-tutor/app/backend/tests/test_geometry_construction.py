"""geometry-construction, server side (first build, cycle 40): schema and constraints, layout, no solution data before rung 4,
labelling and pairing grades, locks, answer endpoint, ladder effects, teacher row, privacy, planner filter. Mock provider only,
synthetic data only."""

from __future__ import annotations

import copy
import json
import logging
from dataclasses import replace
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.api import routes
from amt.artifacts import geometry_construction as gc
from amt.artifacts.registry import ArtifactError, manifest, schema, validate_params
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.session.store import Session

BASE = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(BASE.curriculum_dir, BASE.curriculum_version)
ALLOW = CUR.event_allow_list
LABEL_ITEMS = ("prob-py-01", "prob-py-02", "prob-py-c1")
PAIR_ITEM = "prob-tc-03"
SERVED = (*LABEL_ITEMS, PAIR_ITEM)
DEFERRED = ("prob-py-03", "prob-py-04", "prob-tc-01", "prob-tc-02", "prob-tc-04", "prob-tc-c1", "prob-tc-s1")
HYP = {"prob-py-01": "AB", "prob-py-02": "AB", "prob-py-c1": "AB"}
UNKNOWN_VALUE = {"prob-py-01": "5", "prob-py-02": "12", "prob-py-c1": "10"}


def make(item_id: str = "prob-py-01", rung: int = 1, **kw: Any) -> gc.GeometryConstructionArtifact:
    return gc.build(CUR.item(item_id), "en", rung, **kw)


def item_with(params: dict[str, Any], base: str = "prob-py-01", **extra: Any) -> dict[str, Any]:
    item = copy.deepcopy(CUR.item(base))
    item["artifact"] = {"template": "geometry-construction", "params": params}
    item.update(extra)
    return item


RIGHT = {"AB": "hypotenuse", "AC": "leg", "BC": "leg"}
SWAPPED = {"AB": "leg", "AC": "leg", "BC": "hypotenuse"}
PAIRS_RIGHT = [("A", "D"), ("B", "E"), ("C", "F")]


# -- manifest, schema, params --------------------------------------------------------------------------------------------------
def test_manifest_and_schema_file() -> None:
    m = manifest()["geometry-construction"]
    assert m["events"] == ["interaction", "answer_submitted", "step_completed", "reset"]
    modes = {x["id"]: x for x in m["modes"]}
    assert len(modes) == 7  # the schema and manifest keep all 7 modes; the first build renders 3
    assert modes["show_solution"]["reveals_solution"] and modes["show_solution"]["min_rung"] == 4
    assert modes[gc.LABEL_MODE]["min_rung"] == 1 and not modes[gc.LABEL_MODE]["reveals_method"]
    assert schema("geometry-construction")["$id"] == "geometry-construction"


def test_every_v09_geometry_bank_item_validates_except_the_known_bad_mode() -> None:
    owners = sorted(
        i for i in CUR._bank if CUR._bank[i].get("artifact", {}).get("template") == "geometry-construction"
    )  # noqa: SLF001
    assert set(SERVED) <= set(owners) and set(DEFERRED) <= set(owners)
    for i in owners:
        params = {"schema_version": "0.1", **CUR.item(i)["artifact"]["params"]}
        if i == "prob-tc-s1":  # label_included_angle is in no schema enum (spec "First build scope", defect)
            with pytest.raises(ArtifactError):
                validate_params("geometry-construction", params)
        else:
            validate_params("geometry-construction", params)


@pytest.mark.parametrize(
    "params",
    [
        # a right triangle with sides 3, 4, 6
        {
            "mode": gc.LABEL_MODE,
            "triangles": [{"labels": "ABC", "right_angle_at": "C", "sides": {"AC": 3, "BC": 4, "AB": 6}}],
        },
        # a Hebrew letter label
        {
            "mode": gc.LABEL_MODE,
            "triangles": [{"labels": "אבג", "right_angle_at": "C", "sides": {"AC": 3, "BC": 4}}],
        },
        # two unknown sides
        {
            "mode": gc.LABEL_MODE,
            "triangles": [{"labels": "ABC", "right_angle_at": "C", "sides": {"AC": 3}, "unknown": "AB"}],
        },
        # right angle at a vertex that is not in the labels
        {
            "mode": gc.LABEL_MODE,
            "triangles": [
                {"labels": "ABC", "right_angle_at": "D", "sides": {"AC": 3, "BC": 4}, "unknown": "AB"}
            ],
        },
        # no right angle at all
        {
            "mode": gc.LABEL_MODE,
            "triangles": [{"labels": "ABC", "sides": {"AC": 3, "BC": 4}, "unknown": "AB"}],
        },
        # a side of another figure
        {
            "mode": gc.LABEL_MODE,
            "triangles": [
                {"labels": "ABC", "right_angle_at": "C", "sides": {"AC": 3, "BD": 4}, "unknown": "AB"}
            ],
        },
        # the unknown side already has a length
        {
            "mode": gc.LABEL_MODE,
            "triangles": [
                {
                    "labels": "ABC",
                    "right_angle_at": "C",
                    "sides": {"AC": 3, "BC": 4, "AB": 5},
                    "unknown": "AB",
                }
            ],
        },
        # a leg longer than the hypotenuse
        {
            "mode": gc.LABEL_MODE,
            "triangles": [
                {"labels": "ABC", "right_angle_at": "C", "sides": {"AB": 3, "AC": 4}, "unknown": "BC"}
            ],
        },
        # a repeated vertex letter
        {
            "mode": gc.LABEL_MODE,
            "triangles": [{"labels": "AAB", "right_angle_at": "B", "sides": {"AB": 3}, "unknown": "BA"}],
        },
        # a rectangle is not built yet
        {
            "mode": gc.LABEL_MODE,
            "rectangles": [{"labels": "ABCD", "sides": {"AB": 8}, "diagonal": {"AC": 17}}],
        },
    ],
)
def test_inconsistent_labelling_params_are_params_invalid(params: dict[str, Any]) -> None:
    with pytest.raises(ArtifactError) as e:
        gc.build(item_with(params), "en", 1)
    assert e.value.reason_code == "params_invalid"


@pytest.mark.parametrize(
    "triangles, corr",
    [
        # labels ABC and ABD share letters
        (
            [{"labels": "ABC", "sides": {"AB": 4, "BC": 5, "AC": 6}}, {"labels": "ABD"}],
            [["A", "A"], ["B", "B"], ["C", "D"]],
        ),
        # correspondence is not a bijection (D used twice)
        (
            [{"labels": "ABC", "sides": {"AB": 4, "BC": 5, "AC": 6}}, {"labels": "DEF"}],
            [["A", "D"], ["B", "D"], ["C", "F"]],
        ),
        # correspondence names a vertex of neither triangle
        (
            [{"labels": "ABC", "sides": {"AB": 4, "BC": 5, "AC": 6}}, {"labels": "DEF"}],
            [["A", "D"], ["B", "E"], ["C", "G"]],
        ),
        # triangle inequality fails
        (
            [{"labels": "ABC", "sides": {"AB": 1, "BC": 2, "AC": 6}}, {"labels": "DEF"}],
            [["A", "D"], ["B", "E"], ["C", "F"]],
        ),
        # the copy's given side disagrees with the first triangle
        (
            [{"labels": "ABC", "sides": {"AB": 4, "BC": 5, "AC": 6}}, {"labels": "DEF", "sides": {"DE": 9}}],
            [["A", "D"], ["B", "E"], ["C", "F"]],
        ),
        # not all three sides of the first triangle are given
        (
            [{"labels": "ABC", "sides": {"AB": 4, "BC": 5}}, {"labels": "DEF"}],
            [["A", "D"], ["B", "E"], ["C", "F"]],
        ),
    ],
)
def test_inconsistent_pairing_params_are_params_invalid(triangles: list[Any], corr: list[Any]) -> None:
    item = item_with({"mode": gc.PAIR_MODE, "triangles": triangles, "correspondence": corr}, PAIR_ITEM)
    with pytest.raises(ArtifactError) as e:
        gc.build(item, "en", 1)
    assert e.value.reason_code == "params_invalid"


def test_correspondence_is_required_and_a_single_triangle_is_refused_for_pairing() -> None:
    one = {"mode": gc.PAIR_MODE, "triangles": [{"labels": "ABC", "sides": {"AB": 4, "BC": 5, "AC": 6}}]}
    for params in (one, {**one, "correspondence": [["A", "D"], ["B", "E"], ["C", "F"]]}):
        with pytest.raises(ArtifactError):
            gc.build(item_with(params, PAIR_ITEM), "en", 1)


def test_the_registry_accepts_pattern_properties_and_exclusive_bounds() -> None:
    base = {"schema_version": "0.1", "mode": gc.LABEL_MODE}
    ok = {**base, "triangles": [{"labels": "ABC", "sides": {"AB": 3}, "angles": {"A": 40}}]}
    validate_params("geometry-construction", ok)
    for bad in (
        {"sides": {"AB": 0}},  # exclusiveMinimum
        {"sides": {"ab": 3}},  # key outside the pattern
        {"angles": {"A": 180}},  # exclusiveMaximum
        {"sides": {"AB": 101}},
    ):
        with pytest.raises(ArtifactError):
            validate_params("geometry-construction", {**base, "triangles": [{"labels": "ABC", **bad}]})


# -- the payload: nothing to solve with before rung 4 -----------------------------------------------------------------------------
@pytest.mark.parametrize("item_id", SERVED)
def test_payload_carries_no_role_value_or_pair_before_rung_4(item_id: str) -> None:
    art = make(item_id)
    out = art.render()
    flat = json.dumps(out).lower()
    assert (
        "solution" not in out and "correspondence" not in flat and "pairs" not in flat and "roles" not in flat
    )
    assert "hypotenuse" not in json.dumps(out["figures"]) and '"leg' not in flat
    for fig in out["figures"]:
        assert fig["unknown"] if "unknown" in fig else True
        assert fig.get("unknown") not in fig["sides"]
    assert out["template_id"] == "geometry-construction" and out["mode"] == out["figure_mode"]


@pytest.mark.parametrize("item_id", LABEL_ITEMS)
def test_unknown_value_is_never_text_in_the_label_payload(item_id: str) -> None:
    fig = make(item_id).render()["figures"][0]
    unknown = fig["unknown"]
    assert unknown == "AB" or unknown == "BC"
    assert unknown not in fig["sides"]
    # the value of the unknown is not among the given lengths either (these items have distinct values)
    assert float(UNKNOWN_VALUE[item_id]) not in fig["sides"].values()


def test_the_given_sides_and_the_right_angle_are_drawn_and_the_unknown_is_named() -> None:
    fig = make("prob-py-01").render()["figures"][0]
    assert fig["labels"] == "ABC" and fig["right_angle_at"] == "C" and fig["sides"] == {"AC": 3, "BC": 4}
    assert set(fig["vertices"]) == {"A", "B", "C"}


def test_drawn_figure_is_to_scale_and_rotation_comes_from_the_item_id_not_the_language() -> None:
    a = make("prob-py-01")
    en = a.render()["figures"][0]["vertices"]
    he = gc.build(CUR.item("prob-py-01"), "he", 1).render()["figures"][0]["vertices"]
    assert en == he  # never mirrored, never language dependent

    def dist(v: dict[str, list[float]], p: str, q: str) -> float:
        return ((v[p][0] - v[q][0]) ** 2 + (v[p][1] - v[q][1]) ** 2) ** 0.5

    ratio = dist(en, "A", "C") / 3
    assert abs(dist(en, "B", "C") / 4 - ratio) < 0.02 and abs(dist(en, "A", "B") / 5 - ratio) < 0.02
    for x, y in en.values():
        assert 0 <= x <= 320 and 0 <= y <= 240
    turns = {gc._quarter_turns(i) for i in ("prob-py-01", "prob-py-02", "prob-py-c1", "x1", "x2", "x3", "x4")}  # noqa: SLF001
    assert turns <= {0, 1, 2, 3} and len(turns) >= 2


def test_pairing_layout_no_vertex_of_the_copy_sits_where_its_partner_sits() -> None:
    out = make(PAIR_ITEM).render()
    first, second = out["figures"]
    assert (
        first["labels"] == "ABC"
        and second["labels"] == "DEF"
        and first["sides"] == {"AB": 4, "AC": 6, "BC": 5}
    )
    assert "sides" in second and second["sides"] == {}

    def rank(v: dict[str, list[float]]) -> dict[str, int]:
        order = sorted(v, key=lambda k: (round(v[k][0], 3), round(v[k][1], 3)))
        return {k: i for i, k in enumerate(order)}

    ra, rb = rank(first["vertices"]), rank(second["vertices"])
    assert all(ra[a] != rb[b] for a, b in PAIRS_RIGHT)  # pairing by position is always a wrong pairing

    # the copy is congruent: same three side lengths
    def sides(v: dict[str, list[float]]) -> list[float]:
        ks = sorted(v)

        def d(p: str, q: str) -> float:
            return float(((v[p][0] - v[q][0]) ** 2 + (v[p][1] - v[q][1]) ** 2) ** 0.5)

        return sorted([round(d(ks[0], ks[1]), 1), round(d(ks[1], ks[2]), 1), round(d(ks[0], ks[2]), 1)])

    assert all(
        abs(x - y) <= 0.3 for x, y in zip(sides(first["vertices"]), sides(second["vertices"]), strict=True)
    )
    # the two figures do not overlap and sit inside the view box
    assert max(x for x, _ in first["vertices"].values()) < min(x for x, _ in second["vertices"].values())
    assert all(0 <= x <= 520 and 0 <= y <= 240 for f in (first, second) for x, y in f["vertices"].values())


# -- rung gating and show_solution -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("item_id", SERVED)
@pytest.mark.parametrize("rung", [1, 2, 3])
def test_show_solution_is_refused_below_rung_4(item_id: str, rung: int) -> None:
    with pytest.raises(ArtifactError) as e:
        make(item_id, rung, mode="show_solution")
    assert e.value.reason_code == "mode_not_allowed_at_rung"


@pytest.mark.parametrize("item_id", SERVED)
def test_the_acting_modes_are_allowed_at_every_rung(item_id: str) -> None:
    for rung in (1, 2, 3, 4):
        assert make(item_id, rung).mode in SUPPORTED_ACTING


SUPPORTED_ACTING = {gc.LABEL_MODE, gc.PAIR_MODE}


def test_show_solution_at_rung_4_draws_the_answer_and_states_no_length() -> None:
    lab = make("prob-py-01", 4, mode="show_solution")
    out = lab.render()
    assert out["mode"] == "show_solution" and out["solution"] == {"hypotenuse": "AB", "legs": ["BC", "AC"]}
    assert UNKNOWN_VALUE["prob-py-01"] not in json.dumps(out["solution"])
    assert (
        "sides" in out["figures"][0] and "AB" not in out["figures"][0]["sides"]
    )  # the unknown still has no length
    pair = make(PAIR_ITEM, 4, mode="show_solution").render()
    assert pair["solution"] == {"pairs": [["A", "D"], ["B", "E"], ["C", "F"]]}


def test_show_solution_in_worked_example_mode_is_allowed_at_any_rung_and_the_record_does_not_act() -> None:
    art = make("prob-py-02", 1, mode="show_solution", worked_example=True)
    assert art.render()["solution"]["hypotenuse"] == "AB"
    for call in (
        lambda: art.submit_roles(ALLOW, roles=RIGHT),
        lambda: art.interaction(ALLOW),
        lambda: art.reset(ALLOW),
    ):
        with pytest.raises(ArtifactError):
            call()


def test_a_mode_that_does_not_belong_to_the_item_is_refused() -> None:
    with pytest.raises(ArtifactError):
        make("prob-py-01", 1, mode=gc.PAIR_MODE)
    with pytest.raises(ArtifactError):
        make("prob-py-01", 1, mode="find_missing_side")


@pytest.mark.parametrize("item_id", DEFERRED)
def test_deferred_modes_are_not_built_and_are_not_eligible(item_id: str) -> None:
    assert gc.eligible(CUR.item(item_id)) is False
    with pytest.raises(ArtifactError):
        make(item_id)


def test_the_worked_figure_needs_the_pairing_layout_too() -> None:
    assert make(PAIR_ITEM, 4, mode="show_solution").render()["figure_mode"] == gc.PAIR_MODE


# -- grading: labelling -----------------------------------------------------------------------------------------------------------
def test_correct_labelling_is_correct_emits_a_step_event_and_locks() -> None:
    art = make("prob-py-02")
    result, events = art.submit_roles(ALLOW, roles=RIGHT)
    assert result == "correct" and art.locked and art.attempts == 1
    assert [(e["kind"], e["result"], e["step_index"], e["attempt_n"]) for e in events] == [
        ("answer_submitted", "correct", None, 1),
        ("step_completed", "correct", 0, 1),
    ]
    for call in (
        lambda: art.submit_roles(ALLOW, roles=RIGHT),
        lambda: art.reset(ALLOW),
        lambda: art.interaction(ALLOW),
    ):
        with pytest.raises(ArtifactError):
            call()


def test_swapped_labelling_is_partial_with_the_items_mc_and_never_incorrect() -> None:
    art = make("prob-py-02")
    result, events = art.submit_roles(ALLOW, roles=SWAPPED)
    assert result == "partial" and not art.locked
    assert [(e["kind"], e["result"], e["mc_id"]) for e in events] == [
        ("answer_submitted", "partial", "MC-pythagoras-leg-hypotenuse-swapped")
    ]
    every_wrong = [  # one hypotenuse, the wrong side (the server requires exactly one)
        {"AB": "leg", "AC": "hypotenuse", "BC": "leg"},
        {"AB": "leg", "AC": "leg", "BC": "hypotenuse"},
    ]
    for roles in every_wrong:
        assert art.submit_roles(ALLOW, roles=roles)[0] == "partial"
    assert art.submit_roles(ALLOW, roles=RIGHT)[0] == "correct"


@pytest.mark.parametrize("item_id", ("prob-py-01", "prob-py-c1"))
def test_items_that_do_not_list_the_role_mc_get_no_mc_id(item_id: str) -> None:
    art = make(item_id)
    _, events = art.submit_roles(ALLOW, roles=SWAPPED)
    assert events[0]["mc_id"] is None


def test_a_side_key_in_either_order_is_the_same_side() -> None:
    art = make("prob-py-01")
    assert art.submit_roles(ALLOW, roles={"BA": "hypotenuse", "CA": "leg", "CB": "leg"})[0] == "correct"


@pytest.mark.parametrize(
    "roles",
    [
        {},
        {"AB": "hypotenuse", "AC": "leg"},  # two sides only
        {"AB": "hypotenuse", "AC": "leg", "BC": "leg", "DE": "leg"},
        {"AB": "hypotenuse", "AC": "leg", "BD": "leg"},  # a side of no figure
        {"AB": "hypotenuse", "AC": "leg", "BC": "base"},  # not a role
        {"AB": "hypotenuse", "BA": "leg", "BC": "leg"},  # the same side twice
        {"AB": "leg", "AC": "leg", "BC": "leg"},  # no hypotenuse
        {"AB": "hypotenuse", "AC": "hypotenuse", "BC": "leg"},  # two
        {"AB": "hypotenuse", "AC": "hypotenuse", "BC": "hypotenuse"},  # three
    ],
)
def test_malformed_roles_are_refused_and_are_not_an_attempt(roles: dict[str, str]) -> None:
    art = make("prob-py-01")
    with pytest.raises(ArtifactError):
        art.submit_roles(ALLOW, roles=roles)
    assert art.attempts == 0 and art.events == 0


# -- grading: pairing -------------------------------------------------------------------------------------------------------------
def test_pairing_correct_partial_incorrect_and_the_lock() -> None:
    art = make(PAIR_ITEM)
    assert art.submit_pairs(ALLOW, pairs=[("A", "E"), ("B", "D"), ("C", "F")])[0] == "partial"  # one right
    assert art.submit_pairs(ALLOW, pairs=[("A", "D"), ("B", "F"), ("C", "E")])[0] == "partial"  # one right
    result, events = art.submit_pairs(
        ALLOW, pairs=[("A", "E"), ("B", "F"), ("C", "D")]
    )  # a cyclic shift: 0 right
    assert result == "incorrect" and events[0]["mc_id"] == "MC-vertex-correspondence-mismatch"
    assert not art.locked
    result, events = art.submit_pairs(ALLOW, pairs=PAIRS_RIGHT)
    assert result == "correct" and art.locked and len(events) == 1 and events[0]["mc_id"] is None
    assert [e for e in events if e["kind"] == "step_completed"] == []  # no step event in this mode
    with pytest.raises(ArtifactError):
        art.submit_pairs(ALLOW, pairs=PAIRS_RIGHT)
    with pytest.raises(ArtifactError):
        art.reset(ALLOW)


def test_two_right_pairs_cannot_happen_in_a_bijection_so_partial_is_always_exactly_one_right() -> None:
    art = make(PAIR_ITEM)
    import itertools

    seen = set()
    for perm in itertools.permutations("DEF"):
        r, _ = art.submit_pairs(ALLOW, pairs=list(zip("ABC", perm, strict=True)))
        seen.add(r)
        art.locked = False
    assert seen == {"correct", "partial", "incorrect"}


@pytest.mark.parametrize(
    "pairs",
    [
        [],
        [("A", "D"), ("B", "E")],
        [("A", "D"), ("A", "E"), ("C", "F")],  # a vertex in two pairs
        [("A", "D"), ("B", "D"), ("C", "F")],
        [("A", "D"), ("B", "E"), ("C", "G")],  # not a vertex of the second triangle
        [("D", "A"), ("E", "B"), ("F", "C")],  # the wrong way round
    ],
)
def test_malformed_pairs_are_refused_and_are_not_an_attempt(pairs: list[tuple[str, str]]) -> None:
    art = make(PAIR_ITEM)
    with pytest.raises(ArtifactError):
        art.submit_pairs(ALLOW, pairs=pairs)
    assert art.attempts == 0 and art.events == 0


def test_the_wrong_answer_shape_for_the_mode_is_refused() -> None:
    with pytest.raises(ArtifactError):
        make(PAIR_ITEM).submit_roles(ALLOW, roles=RIGHT)
    with pytest.raises(ArtifactError):
        make("prob-py-01").submit_pairs(ALLOW, pairs=PAIRS_RIGHT)


def test_interaction_and_reset_events_carry_no_result_and_no_attempt() -> None:
    art = make("prob-py-01")
    for ev in (art.interaction(ALLOW), art.reset(ALLOW)):
        assert ev["result"] == "none" and ev["attempt_n"] == 0 and ev["mc_id"] is None
    assert art.events == 2


def test_repr_hides_the_answer_key() -> None:
    art = make(PAIR_ITEM)
    assert "correspondence" not in repr(art) and "('A', 'D')" not in repr(art)
    assert "unknown_sq" not in repr(make("prob-py-01"))


# -- HTTP: the answer endpoint, the ladder, the teacher view, privacy --------------------------------------------------------------
def _session(c: TestClient, sid: str) -> Session:
    s: Session | None = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert s is not None
    return s


def _new(c: TestClient, item_id: str = "prob-py-02", rung: int = 2) -> tuple[str, str]:
    sid = c.post("/api/sessions", json={"grade": 8, "track": "standard", "lang": "en"}).json()["session_id"]
    art = gc.build(CUR.item(item_id), "en", rung)
    _session(c, sid).add_artifact(art)
    _session(c, sid).tutor.rung = rung
    return sid, art.artifact_id


def _post(c: TestClient, sid: str, aid: str, **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json=body)


def _events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    return [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"]


def test_labelling_over_http_returns_only_the_verdict_and_stores_content_free_events() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        r = _post(c, sid, aid, kind="answer_submitted", roles=SWAPPED)
        assert r.status_code == 200 and r.json() == {"result": "partial"}
        r = _post(c, sid, aid, kind="answer_submitted", roles=RIGHT)
        assert r.json() == {"result": "correct"}
        ev = _events(c, sid)
        assert [(e["kind"], e["result"], e["mc_id"], e["step_index"], e["attempt_n"]) for e in ev] == [
            ("answer_submitted", "partial", "MC-pythagoras-leg-hypotenuse-swapped", None, 1),
            ("answer_submitted", "correct", None, None, 2),
            ("step_completed", "correct", None, 0, 2),
        ]
        assert all(
            set(e) == {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}
            for e in ev
        )
        assert _post(c, sid, aid, kind="answer_submitted", roles=RIGHT).status_code == 422
        assert _post(c, sid, aid, kind="reset").status_code == 422


def test_pairing_over_http_and_the_wrong_streak() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c, PAIR_ITEM)
        tutor = _session(c, sid).tutor.signals
        before = tutor.wrong_streak
        _post(c, sid, aid, kind="answer_submitted", pairs=[["A", "E"], ["B", "F"], ["C", "D"]])
        assert tutor.wrong_streak == before + 1  # 0 right counts
        _post(c, sid, aid, kind="answer_submitted", pairs=[["A", "E"], ["B", "D"], ["C", "F"]])
        assert tutor.wrong_streak == before + 1  # partial: no change
        assert _post(
            c, sid, aid, kind="answer_submitted", pairs=[["A", "D"], ["B", "E"], ["C", "F"]]
        ).json() == {"result": "correct"}
        assert tutor.wrong_streak == 0
        assert [(e["result"], e["kind"]) for e in _events(c, sid)] == [
            ("incorrect", "answer_submitted"),
            ("partial", "answer_submitted"),
            ("correct", "answer_submitted"),
        ]


def test_labelling_never_feeds_wrong_streak() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        tutor = _session(c, sid).tutor.signals
        before = tutor.wrong_streak
        for _ in range(3):
            _post(c, sid, aid, kind="answer_submitted", roles=SWAPPED)
        assert tutor.wrong_streak == before


def test_interaction_and_reset_over_http() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        assert _post(c, sid, aid, kind="interaction").json() == {"result": "none"}
        assert _post(c, sid, aid, kind="reset").json() == {"result": "reset"}
        assert [(e["kind"], e["result"]) for e in _events(c, sid)] == [
            ("interaction", "none"),
            ("reset", "none"),
        ]


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "answer_submitted"},  # neither shape
        {"kind": "answer_submitted", "roles": RIGHT, "pairs": [["A", "D"], ["B", "E"], ["C", "F"]]},  # both
        {"kind": "answer_submitted", "roles": {"AB": "hypotenuse", "AC": "leg", "BC": "base"}},
        {"kind": "answer_submitted", "roles": {"ab": "leg"}},
        {"kind": "answer_submitted", "roles": {"AB": "hypotenuse", "AC": "leg"}},  # missing a side
        {
            "kind": "answer_submitted",
            "pairs": [["A", "D"], ["B", "E"], ["C", "F"]],
        },  # wrong shape for the mode
        {"kind": "answer_submitted", "option_id": "o_abcdef"},
        {"kind": "answer_submitted", "values": {"x": "3"}},
        {"kind": "step_completed", "roles": RIGHT},
        {"kind": "interaction", "roles": RIGHT},
        {"kind": "answer_submitted", "roles": RIGHT, "handles": [[0, 1]]},
        {"kind": "answer_submitted", "handles": [[0, 1]]},
        {"kind": "answer_submitted", "answer": "5"},
        {"kind": "answer_submitted", "roles": {"AB": "hypotenuse", "AC": "leg", "BC": "leg", "DE": "leg"}},
    ],
)
def test_malformed_requests_are_422_and_store_no_event(body: dict[str, Any]) -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        assert _post(c, sid, aid, **body).status_code == 422
        assert _events(c, sid) == []
        assert (
            _post(c, sid, aid, kind="answer_submitted", roles=RIGHT).status_code == 200
        )  # the artifact is still usable


def test_roles_and_pairs_are_refused_for_every_other_template() -> None:
    from amt.artifacts import equation_balancer as eb

    with TestClient(create_app(BASE)) as c:
        sid = c.post("/api/sessions", json={"grade": 8, "track": "standard", "lang": "en"}).json()[
            "session_id"
        ]
        art = eb.build(CUR.item("prob-sy-03"), "en", 2)
        _session(c, sid).add_artifact(art)
        assert _post(c, sid, art.artifact_id, kind="answer_submitted", roles=RIGHT).status_code == 422
        assert _post(c, sid, art.artifact_id, kind="answer_submitted", pairs=[["A", "D"]]).status_code == 422


def test_event_over_60_is_ignored_without_error() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        for kind in ["interaction"] * 40 + ["reset"] * 20:  # interactions stop at 40; resets go to 60
            assert _post(c, sid, aid, kind=kind).status_code == 200
        r = _post(c, sid, aid, kind="answer_submitted", roles=RIGHT)
        assert r.status_code == 200 and r.json() == {"result": "none"}
        assert len(_events(c, sid)) == 60


def test_persona_sessions_add_no_signal_from_artifact_events() -> None:
    with TestClient(create_app(BASE)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P03"}).json()["session_id"]
        art = gc.build(CUR.item(PAIR_ITEM), "en", 1)
        _session(c, sid).add_artifact(art)
        before = len([e for e in _session(c, sid).tutor.events if e["event"] == "signal"])
        _post(c, sid, art.artifact_id, kind="answer_submitted", pairs=[["A", "E"], ["B", "F"], ["C", "D"]])
        assert len([e for e in _session(c, sid).tutor.events if e["event"] == "signal"]) == before


def test_teacher_rows_carry_the_template_name_and_result_labels_only() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        _post(c, sid, aid, kind="answer_submitted", roles=SWAPPED)
        _post(c, sid, aid, kind="answer_submitted", roles=RIGHT)
        body = c.get(f"/api/sessions/{sid}/events").json()
        assert [(r["template"], r["row"]) for r in body["teacher_rows"]][:1] == [
            ("Geometric drawing", "artifact")
        ] or all(r["template"] == "Geometric drawing" for r in body["teacher_rows"])
        assert {r["template"] for r in body["teacher_rows"]} == {"Geometric drawing"}
        blob = json.dumps(body["teacher_rows"])
        assert "hypotenuse" not in blob and "AB" not in blob and "12" not in blob
        he = c.get(f"/api/sessions/{sid}/events", params={"lang": "he"}).json()
        assert {r["template"] for r in he["teacher_rows"]} == {CUR.term("geometric-drawing", "he")}


def test_teacher_name_follows_the_glossary_term() -> None:
    names = yaml.safe_load((BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    assert names["geometry-construction"]["he"] == CUR.term("geometric-drawing", "he") == "שרטוט גיאומטרי"
    assert names["geometry-construction"]["en"] == "Geometric drawing"
    assert names["equation-balancer"]["he"] == CUR.term("solving-equations", "he") == "פתרון משוואות"


def test_no_content_reaches_events_or_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        _post(c, sid, aid, kind="answer_submitted", roles=SWAPPED)
        _post(c, sid, aid, kind="interaction")
        _post(c, sid, aid, kind="answer_submitted", roles=RIGHT)
        blob = json.dumps(_session(c, sid).tutor.events, ensure_ascii=False).replace(
            gc.ROLE_MC, ""
        )  # a catalog id is allowed
        assert "hypotenuse" not in blob and "roles" not in blob and "AB" not in blob
    text = "\n".join(
        r.getMessage() + json.dumps({k: str(v) for k, v in r.__dict__.items()})
        for r in caplog.records
        if r.name.startswith("amt")
    )  # the test client's own httpx lines are not the server
    assert "hypotenuse" not in text and "roles" not in text and aid not in text and '"AB"' not in text


# -- scripted wiring: the SSE part, the planner filter ----------------------------------------------------------------------------
def _fresh(rung: int) -> Session:
    s = Session(id="s", grade=8, track="standard", lang="en", last_seen=0.0)
    s.tutor.rung = rung
    return s


def test_artifact_part_builds_the_figure_and_registers_it() -> None:
    s = _fresh(1)
    spec = {"template": "geometry-construction", "mode": gc.LABEL_MODE, "from_problem": "prob-py-01"}
    part = routes._artifact_part(s, CUR, "P03", "en", spec)  # noqa: SLF001
    assert part is not None and b"event: artifact\n" in part
    data = json.loads(part.decode().split("data: ", 1)[1])
    assert data["template_id"] == "geometry-construction" and "solution" not in data and "roles" not in data
    assert len(s.artifacts) == 1 and s.tutor.events == []


def test_artifact_part_without_a_spec_mode_uses_the_items_own_mode() -> None:
    s = _fresh(1)
    part = routes._artifact_part(
        s, CUR, "P03", "en", {"template": "geometry-construction", "from_problem": PAIR_ITEM}
    )  # noqa: SLF001
    assert part is not None and json.loads(part.decode().split("data: ", 1)[1])["mode"] == gc.PAIR_MODE


@pytest.mark.parametrize("item_id", DEFERRED)
def test_a_deferred_mode_item_yields_no_artifact_and_no_artifact_failed_event(item_id: str) -> None:
    s = _fresh(2)
    spec = {"template": "geometry-construction", "from_problem": item_id}
    assert routes._artifact_part(s, CUR, "P03", "en", spec) is None  # noqa: SLF001
    assert s.tutor.events == [] and s.artifacts == {}
    with_mode = {**spec, "mode": CUR.item(item_id)["artifact"]["params"]["mode"]}
    assert routes._artifact_part(s, CUR, "P03", "en", with_mode) is None  # noqa: SLF001
    assert s.tutor.events == []


def test_show_solution_through_the_planner_is_refused_below_rung_4_and_logged() -> None:
    s = _fresh(2)
    spec = {"template": "geometry-construction", "mode": "show_solution", "from_problem": "prob-py-01"}
    part = routes._artifact_part(s, CUR, "P03", "en", spec)  # noqa: SLF001
    assert part is not None and b"artifact_failed" in part and b"mode_not_allowed_at_rung" in part
    assert (
        s.tutor.events[-1]["event"] == "artifact_failed"
        and s.tutor.events[-1]["template_id"] == "geometry-construction"
    )
    assert s.artifacts == {}
    s.tutor.rung = 4
    ok = routes._artifact_part(s, CUR, "P03", "en", spec)  # noqa: SLF001
    assert ok is not None and json.loads(ok.decode().split("data: ", 1)[1])["solution"]["hypotenuse"] == "AB"


def test_a_bad_item_logs_params_invalid() -> None:
    s = _fresh(1)

    class Bad:
        def item(self, *_: Any) -> dict[str, Any]:
            return item_with(
                {
                    "mode": gc.LABEL_MODE,
                    "triangles": [
                        {"labels": "ABC", "right_angle_at": "C", "sides": {"AC": 3, "BC": 4, "AB": 6}}
                    ],
                }
            )

        event_allow_list = ALLOW

    part = routes._artifact_part(
        s, Bad(), "P03", "en", {"template": "geometry-construction", "from_problem": "x"}
    )  # type: ignore[arg-type]  # noqa: SLF001
    assert part is not None and b"params_invalid" in part
    assert s.tutor.events[-1]["reason_code"] == "params_invalid"


def test_a_role_map_without_exactly_one_hypotenuse_is_422_with_no_event() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        for roles in (
            {"AB": "leg", "AC": "leg", "BC": "leg"},
            {"AB": "hypotenuse", "AC": "hypotenuse", "BC": "leg"},
        ):
            r = _post(c, sid, aid, kind="answer_submitted", roles=roles)
            assert r.status_code == 422 and r.json()["detail"] == "params_invalid"
        assert _events(c, sid) == []


def test_interactions_stop_at_40_but_check_and_reset_are_still_accepted() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        for _ in range(45):
            r = _post(c, sid, aid, kind="interaction")
            assert r.status_code == 200 and r.json() == {"result": "none"}
        assert len(_events(c, sid)) == 40  # the 41st interaction on is ignored, no event
        r = _post(c, sid, aid, kind="reset")
        assert r.json() == {"result": "reset"} and len(_events(c, sid)) == 41
        r = _post(c, sid, aid, kind="answer_submitted", roles=RIGHT)
        assert r.json() == {"result": "correct"}
        assert [e["kind"] for e in _events(c, sid)][-2:] == ["answer_submitted", "step_completed"]
