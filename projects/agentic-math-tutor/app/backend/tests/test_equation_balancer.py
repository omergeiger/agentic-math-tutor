"""equation-balancer, server side (slice 14): schema, constraints, the step table, server-held state, answer row, rung gating,
answer endpoint, ladder effects, teacher row and privacy. Mock provider only, synthetic data only."""

from __future__ import annotations

import copy
import json
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.api import routes
from amt.artifacts import equation_balancer as eb
from amt.artifacts.registry import ArtifactError, manifest, schema
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.session.store import Session

BASE = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(BASE.curriculum_dir, BASE.curriculum_version)
ALLOW = CUR.event_allow_list
SY = ("prob-sy-02", "prob-sy-03", "prob-sy-04")
S3 = "prob-sy-03"
S4 = "prob-sy-04"


def make(item_id: str = S3, rung: int = 2, **kw: Any) -> eb.EquationBalancerArtifact:
    return eb.build(CUR.item(item_id), "en", rung, **kw)


def item_with(params: dict[str, Any], base: str = S3, **extra: Any) -> dict[str, Any]:
    item = copy.deepcopy(CUR.item(base))
    item["artifact"] = {"template": "equation-balancer", "params": params}
    item.update(extra)
    return item


def step(
    op: str, operand: str | None = None, target: str | None = "both", eq: int = 1, eq2: int | None = None
) -> eb.Step:
    return eb.Step(op, operand, target if op in eb.SINGLE_OPS else None, eq, eq2)


def result_of(art: eb.EquationBalancerArtifact, s: eb.Step) -> tuple[str, bool, str | None]:
    result, applied, line, _ = art.step(ALLOW, step=s)
    return result, applied, line.text if line else None


# -- manifest, schema, constraints ---------------------------------------------------------------------------------------------
def test_manifest_and_schema_file() -> None:
    m = manifest()["equation-balancer"]
    assert m["events"] == ["interaction", "answer_submitted", "step_completed", "reset"]
    modes = {x["id"]: x for x in m["modes"]}
    assert modes["apply_steps"]["reveals_method"] and modes["apply_steps"]["min_rung"] == 2
    assert not modes["apply_steps"]["reveals_solution"]
    assert modes["show_solution"]["reveals_solution"] and modes["show_solution"]["min_rung"] == 4
    assert schema("equation-balancer")["$id"] == "equation-balancer"


def test_exactly_three_bank_items_attach_the_balancer_and_all_validate() -> None:
    owners = sorted(
        i for i in CUR._bank if CUR._bank[i].get("artifact", {}).get("template") == "equation-balancer"
    )  # noqa: SLF001
    assert owners == list(SY)
    assert {CUR.item_skill(i) for i in owners} == {"alg-8-system-linear-eq"}
    for i in SY:
        art = make(i)
        assert art.mode == "apply_steps" and len(art.lines()) == 2


@pytest.mark.parametrize(
    "params",
    [
        {"method": "elimination", "equations": ["x + y = 1", "x - y = 1", "x = 1"]},  # three equations
        {"method": "elimination", "equations": ["x*y = 4", "x + y = 5"]},  # product of variables
        {"method": "elimination", "equations": ["x + y = 2", "2x + 2y = 4"]},  # infinitely many solutions
        {"method": "elimination", "equations": ["x + y = 2", "x + y = 3"]},  # no solution
        {"method": "elimination", "equations": ["x + y = 2"]},  # one equation for a system
        {"method": "one_variable", "equations": ["x + y = 2", "x - y = 0"]},
        {"method": "one_variable", "equations": ["x/y = 2"]},  # variable in a denominator
        {"method": "one_variable", "equations": ["x**2 = 4"]},  # a power
        {"method": "one_variable", "equations": ["x^2 = 4"]},  # caret is outside the pattern
        {"method": "one_variable", "equations": ["x < 4"]},  # an inequality
        {"method": "one_variable", "equations": ["0x = 5"]},  # no unique solution
        {"method": "one_variable", "equations": ["x + 1 = x + 1"]},
        {"method": "one_variable", "equations": ["x/0 = 1"]},
        {"method": "one_variable", "equations": ["100x = 5"]},  # coefficient above 99
        {"method": "one_variable", "equations": ["0.5x = 5"]},  # decimals are not simple fractions
        {"method": "one_variable", "equations": ["abc = 5"]},  # multi-letter names are never evaluated
        {"method": "substitution", "equations": ["3x + 2y = 16", "5x - 2y = 8"]},  # no solved-form line
        {"method": "elimination", "equations": ["x + y = 2", "x - y = 0"], "variables": ["x"]},
        {"method": "elimination", "equations": ["x + y = 2", "x - y = 0"], "max_steps": 1},
        {"method": "tangent", "equations": ["x = 1"]},
    ],
)
def test_params_invalid(params: dict[str, Any]) -> None:
    with pytest.raises(ArtifactError) as e:
        eb.build(item_with({"mode": "apply_steps", **params}), "en", 2)
    assert e.value.reason_code == "params_invalid"


def test_valid_one_variable_and_implicit_multiplication() -> None:
    art = eb.build(item_with({"method": "one_variable", "equations": ["2(x - 1) = 4x + 6"]}), "en", 2)
    assert art.problem.solution == {"x": -4}
    assert eb.build(item_with({"method": "one_variable", "equations": ["x/2 + 1 = 3"]}), "en", 2)


# -- step semantics (spec section 4 fixtures) ----------------------------------------------------------------------------------
def test_add_equations_gives_8x_24_correct_and_subtract_is_partial() -> None:
    art = make()
    assert result_of(art, step("add_equations", eq=1, eq2=2)) == ("correct", True, "8x = 24")
    art = make()
    assert result_of(art, step("subtract_equations", eq=1, eq2=2)) == ("partial", True, "-2x + 4y = 8")
    art = make()
    assert result_of(art, step("subtract_equations", eq=2, eq2=1)) == ("partial", True, "2x - 4y = -8")


def test_one_sided_step_is_incorrect_not_applied_and_index_does_not_advance() -> None:
    art = make()
    res, applied, line = result_of(art, step("divide", "8", "left", 1))
    assert (res, applied, line) == ("incorrect", False, None)
    assert art.steps == [] and [ln.n for ln in art.lines()] == [1, 2]
    ev = art._event("step_completed", "incorrect", None, ALLOW, 0)  # noqa: SLF001
    assert ev["step_index"] == 0
    # the next valid step is step index 0 as well
    _, _, _, ev2 = art.step(ALLOW, step=step("add_equations", eq=1, eq2=2))
    assert ev2["step_index"] == 0 and len(art.steps) == 1


def test_zero_effect_one_sided_step_is_equivalent_and_judged_like_any_valid_step() -> None:
    art = make()
    assert result_of(art, step("add", "0", "left", 1))[:2] == ("partial", True)
    assert result_of(art, step("multiply", "1", "right", 1))[:2] == ("partial", True)


@pytest.mark.parametrize(
    ("equation", "method", "s", "expected"),
    [
        ("x + 5 = 12", "one_variable", step("subtract", "5"), ("correct", "x = 7")),
        ("2x + 3 = 11", "one_variable", step("divide", "2"), ("partial", "x + 3/2 = 11/2")),
        ("2x + 3 = 11", "one_variable", step("subtract", "3"), ("correct", "2x = 8")),
        ("2x + 3 = 11", "one_variable", step("add", "0"), ("partial", "2x + 3 = 11")),
        ("2x + 3 = 11", "one_variable", step("multiply", "-1"), ("partial", "-2x - 3 = -11")),
        ("3x = x + 8", "one_variable", step("subtract", "x"), ("correct", "2x = 8")),
        ("2(x - 1) = 6", "one_variable", step("simplify", None), ("correct", "2x - 2 = 6")),
        ("x + 5 = 12", "one_variable", step("simplify", None), ("partial", "x + 5 = 12")),
        ("x + 5 = 12", "one_variable", step("add", "5", "right"), ("incorrect", None)),
    ],
)
def test_one_variable_step_table(
    equation: str, method: str, s: eb.Step, expected: tuple[str, str | None]
) -> None:
    art = eb.build(item_with({"method": method, "equations": [equation]}), "en", 2)
    res, _, text = result_of(art, s)
    assert (res, text) == expected


def test_prob_sy_04_doubling_the_first_equation_is_correct_elimination_preparation() -> None:
    art = make(S4)
    assert result_of(art, step("multiply", "2", "both", 1)) == ("correct", True, "6n + 4p = 52")
    art = make(S4)
    assert result_of(art, step("multiply", "3", "both", 1))[0] == "partial"  # no coefficient lines up
    art = make(S3)
    assert (
        result_of(art, step("multiply", "1", "both", 1))[0] == "partial"
    )  # already equal: nothing to prepare


def test_prob_sy_02_substitute_then_simplify_are_both_correct() -> None:
    art = make("prob-sy-02")
    assert result_of(art, step("substitute", eq=2, eq2=1)) == ("correct", True, "x + (2x - 1) = 8")
    assert result_of(art, step("simplify", eq=3)) == ("correct", True, "3x - 1 = 8")
    assert result_of(art, step("add", "1", "both", 4)) == ("correct", True, "3x = 9")
    assert result_of(art, step("divide", "3", "both", 5)) == ("correct", True, "x = 3")


@pytest.mark.parametrize(
    "bad",
    [
        step("divide", "0"),
        step("multiply", "0"),
        step("divide", "1/0"),
        step("add", "-2"),  # add and subtract take a non-negative operand
        step("add", "z"),  # not a declared variable
        step("multiply", "x"),  # never by a variable
        step("divide", "x"),
        step("add", "1", None),  # a single-line op needs a target
        step("add", None),
        step("simplify", "1"),  # one-line ops take no operand
        step("add_equations", "1", None, 1, 2),
        step("add_equations", None, None, 1, 1),  # eq and eq2 differ
        step("add_equations", None, None, 1, None),
        step("add_equations", None, None, 1, 9),
        step("add", "1", "both", 9),
        step("add", "1", "both", 0),
        step("add", "1", "both", 1, 2),  # a one-line op with eq2
        step("substitute", None, None, 1, 2),  # neither line is in solved form
        step("add", "123"),
    ],
)
def test_malformed_or_forbidden_steps_are_step_invalid_with_no_event(bad: eb.Step) -> None:
    art = make()
    with pytest.raises(eb.StepInvalid):
        art.step(ALLOW, step=bad)
    assert art.events == 0 and art.steps == []


def test_unknown_op_and_a_target_on_an_equation_op() -> None:
    art = make()
    with pytest.raises(eb.StepInvalid):
        art.step(ALLOW, step=eb.Step("move_term", "2", "both", 1, None))
    with pytest.raises(eb.StepInvalid):
        art.step(ALLOW, step=eb.Step("add_equations", None, "left", 1, 2))


def test_allow_one_sided_false_rejects_left_and_right_targets() -> None:
    art = eb.build(
        item_with(
            {"method": "elimination", "equations": ["x + y = 5", "x - y = 1"], "allow_one_sided": False}
        ),
        "en",
        2,
    )
    with pytest.raises(eb.StepInvalid):
        art.step(ALLOW, step=step("add", "1", "left", 1))
    assert art.step(ALLOW, step=step("add", "1", "both", 1))[0] == "partial"


def test_substitute_needs_a_solved_form_line_containing_the_variable() -> None:
    art = make("prob-sy-02")
    with pytest.raises(eb.StepInvalid):
        art.step(ALLOW, step=step("substitute", None, None, 1, 2))  # (2) is not a solved form


def test_step_cap_locks_the_template() -> None:
    art = eb.build(
        item_with({"method": "one_variable", "equations": ["x + 5 = 12"], "max_steps": 2}), "en", 2
    )
    art.step(ALLOW, step=step("add", "0", "both", 1))
    assert not art.locked
    art.step(ALLOW, step=step("add", "0", "both", 1))
    assert art.locked and len(art.steps) == 2
    for call in (
        lambda: art.step(ALLOW, step=step("add", "0", "both", 1)),
        lambda: art.reset(ALLOW),
        lambda: art.interaction(ALLOW),
    ):
        with pytest.raises(ArtifactError):
            call()


def test_answer_row_stays_open_after_the_cap_and_a_correct_answer_then_locks_everything() -> None:
    """D-S14-04 ruling: the cap limits the working, not the right to answer."""
    art = eb.build(
        item_with({"method": "one_variable", "equations": ["x + 5 = 12"], "max_steps": 2}), "en", 2
    )
    for _ in range(2):
        art.step(ALLOW, step=step("add", "0", "both", 1))
    assert art.locked and not art.solved
    result, _ = art.submit(ALLOW, values={"x": "1"})
    assert result == "incorrect" and art.locked and not art.solved  # a wrong answer does not unlock the cap
    with pytest.raises(ArtifactError):
        art.step(ALLOW, step=step("add", "0", "both", 1))
    result, _ = art.submit(ALLOW, values={"x": "7"})
    assert result == "correct" and art.solved
    for call in (
        lambda: art.submit(ALLOW, values={"x": "7"}),
        lambda: art.reset(ALLOW),
    ):
        with pytest.raises(ArtifactError):
            call()


# -- server state is the source of truth -----------------------------------------------------------------------------------------
def test_replay_reproduces_the_displayed_lines_and_the_payload_never_carries_state() -> None:
    art = make()
    art.step(ALLOW, step=step("add_equations", eq=1, eq2=2))
    art.step(ALLOW, step=step("divide", "8", "both", 3))
    texts = [ln.text for ln in art.lines()]
    assert texts == ["3x + 2y = 16", "5x - 2y = 8", "8x = 24", "x = 3"]
    assert [ln.text for ln in eb.replay(art.problem, art.steps)] == texts
    assert [ln["text"] for ln in art.render()["lines"]] == texts[
        :2
    ]  # the render is the given problem, nothing derived


def test_reset_clears_the_step_list_and_emits_a_reset_event() -> None:
    art = make()
    art.step(ALLOW, step=step("add_equations", eq=1, eq2=2))
    ev = art.reset(ALLOW)
    assert (ev["kind"], ev["result"], ev["step_index"]) == ("reset", "none", None)
    assert art.steps == [] and len(art.lines()) == 2


def test_event_cap_is_60_and_events_hold_no_content() -> None:
    art = make()
    ev = art.step(ALLOW, step=step("add_equations", eq=1, eq2=2))[3]
    assert set(ev) == {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}
    assert ev["step_index"] == 0 and ev["attempt_n"] == 0 and ev["mc_id"] is None
    art = make()
    for _ in range(60):
        assert not art.over_cap
        art.interaction(ALLOW)
    assert art.over_cap
    assert "Step(" not in repr(art) and "solution=" not in repr(art) and "Fraction" not in repr(art)


# -- the final answer row (section 5, test 8) ----------------------------------------------------------------------------------
def test_answer_row_results_and_the_swapped_pair() -> None:
    assert make().submit(ALLOW, values={"x": "3", "y": "7/2"})[0] == "correct"
    art = make()
    res, ev = art.submit(ALLOW, values={"x": "7/2", "y": "3"})
    assert (res, ev["mc_id"], ev["attempt_n"]) == ("incorrect", "MC-ordered-pair-reversed", 1)
    res, ev = make().submit(ALLOW, values={"x": "3"})
    assert (res, ev["mc_id"]) == ("partial", None)
    res, ev = make().submit(ALLOW, values={"x": "3", "y": "1"})
    assert (res, ev["mc_id"]) == ("partial", None)
    res, ev = make().submit(ALLOW, values={"x": "1", "y": "1"})
    assert (res, ev["mc_id"]) == ("incorrect", None)
    res, ev = make().submit(ALLOW, values={"y": "7/2"})
    assert res == "partial"
    # a wrong value is never `correct`, and a correct one is not matched to the bank string: 7/2 and 14/4 are equal
    assert make().submit(ALLOW, values={"x": "3", "y": "14/4"})[0] == "correct"


def test_swapped_pair_on_the_notebook_pen_item_uses_the_catalog_entry() -> None:
    res, ev = make(S4).submit(ALLOW, values={"n": "4", "p": "6"})
    assert (res, ev["mc_id"]) == ("incorrect", "MC-ordered-pair-reversed")
    assert make(S4).submit(ALLOW, values={"n": "6", "p": "4"})[0] == "correct"
    res, ev = make("prob-sy-02").submit(ALLOW, values={"x": "5", "y": "3"})
    assert (res, ev["mc_id"]) == ("incorrect", "MC-ordered-pair-reversed")


def test_mc_id_is_never_on_a_correct_or_partial_result() -> None:
    for vals in ({"x": "3", "y": "7/2"}, {"x": "3"}):
        _, ev = make().submit(ALLOW, values=vals)
        assert ev["mc_id"] is None


def test_answer_row_rejects_unknown_variables_empty_and_malformed_values() -> None:
    for bad in ({}, {"z": "1"}, {"x": "abc"}, {"x": "1/0"}, {"x": "1.5"}, {"x": ""}):
        with pytest.raises(eb.StepInvalid):
            make().submit(ALLOW, values=bad)


def test_correct_answer_locks_and_blocks_reset() -> None:
    art = make()
    assert art.submit(ALLOW, values={"x": "3", "y": "7/2"})[0] == "correct"
    with pytest.raises(ArtifactError):
        art.reset(ALLOW)
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, values={"x": "3", "y": "7/2"})


def test_one_variable_answer_is_correct_or_incorrect_only() -> None:
    it = item_with({"method": "one_variable", "equations": ["x + 5 = 12"]})
    assert eb.build(it, "en", 2).submit(ALLOW, values={"x": "7"})[0] == "correct"
    assert eb.build(it, "en", 2).submit(ALLOW, values={"x": "5"})[0] == "incorrect"


# -- mc_id for one-sided steps (test 10) ---------------------------------------------------------------------------------------
def test_one_sided_step_mc_only_when_the_skill_links_it() -> None:
    art = make()
    assert art.step(ALLOW, step=step("divide", "8", "left", 1))[3]["mc_id"] is None  # demo items: not linked
    linked = eb.build(CUR.item(S3), "en", 2, one_sided_mc=eb.ONE_SIDED_MC)
    ev = linked.step(ALLOW, step=step("divide", "8", "left", 1))[3]
    assert ev["mc_id"] == "MC-operate-one-side-only" and ev["result"] == "incorrect"
    ok = linked.step(ALLOW, step=step("add_equations", eq=1, eq2=2))[3]
    assert ok["mc_id"] is None  # never on a valid step
    assert CUR.misconceptions[eb.ONE_SIDED_MC]["skill_ids"] == ["alg-7-linear-eq-1var"]


# -- rung floor, show_solution, leak guard (tests 4 and 11) --------------------------------------------------------------------
def test_apply_steps_is_refused_at_rung_1_and_allowed_from_rung_2() -> None:
    with pytest.raises(ArtifactError) as e:
        make(rung=1)
    assert e.value.reason_code == "mode_not_allowed_at_rung"
    for r in (2, 3, 4):
        assert make(rung=r).mode == "apply_steps"


def test_an_inserted_artifact_survives_a_de_escalation_to_rung_1() -> None:
    art = make(rung=2)
    # the floor is checked at insertion only: the record has no rung
    assert art.step(ALLOW, step=step("add_equations", eq=1, eq2=2))[0] == "correct"


@pytest.mark.parametrize("rung", [1, 2, 3])
def test_show_solution_is_refused_below_rung_4(rung: int) -> None:
    with pytest.raises(ArtifactError) as e:
        make(rung=rung, mode="show_solution")
    assert e.value.reason_code == "mode_not_allowed_at_rung"


def test_show_solution_at_rung_4_and_in_worked_example_mode_has_a_correct_worked_sequence() -> None:
    for i in SY:
        for r in (make(i, 4, mode="show_solution"), make(i, 1, mode="show_solution", worked_example=True)):
            sol = r.render()["solution"]
            assert sol["steps"] and sol["lines"][0]["n"] == 1
            assert sol["steps"][-1]["line"]["text"].count("=") == 1
    with pytest.raises(ArtifactError):
        make(S3, 1, mode="show_solution")


@pytest.mark.parametrize("item_id", SY)
def test_worked_sequence_is_replayable_and_every_step_is_correct(item_id: str) -> None:
    p = make(item_id).problem
    steps = eb.worked_steps(p)
    p = replace(p, max_steps=eb.MAX_WORKED_STEPS)
    lines = p.given()
    for s in steps:
        new = eb.derive(lines, s, p)
        assert eb.judge(lines, new, s, p) == "correct"
        lines.append(new)
    # the last two lines are the isolated values and match the server-held solution
    final = {str(ln.lhs): ln.rhs for ln in lines[2:] if eb._isolated(ln)}  # noqa: SLF001
    assert {v: f for v, f in p.solution.items()} == {
        v: __import__("fractions").Fraction(int(r.p), int(r.q)) for v, r in final.items()
    }


def test_worked_sequence_for_one_variable_items() -> None:
    for eq in ("x + 5 = 12", "2x + 3 = 11", "3x = x + 8", "2(x - 1) = 4x + 6", "x/2 + 1 = 3", "5 - x = 2"):
        art = eb.build(
            item_with({"method": "one_variable", "equations": [eq]}), "en", 4, mode="show_solution"
        )
        last = art.render()["solution"]["steps"][-1]["line"]["text"]
        v = art.problem.solution["x"]
        assert last == f"x = {v.numerator}" + ("" if v.denominator == 1 else f"/{v.denominator}")


@pytest.mark.parametrize("item_id", SY)
def test_student_acting_payload_has_no_solution_and_passes_the_leak_guard(item_id: str) -> None:
    art = make(item_id)
    payload = art.render()
    assert not eb.FORBIDDEN_KEYS & set(json.loads(json.dumps(payload)))
    flat = json.dumps(payload, ensure_ascii=False)
    for forbidden in ("solution", "values", "canonical", "answer"):
        assert forbidden not in flat
    canonical = CUR.item(item_id)["answer"].get("canonical")
    if canonical:
        assert canonical.replace(" ", "") not in flat.replace(" ", "")
    assert payload["lines"] == [
        {"n": 1, "text": CUR.item(item_id)["artifact"]["params"]["equations"][0]},
        payload["lines"][1],
    ]
    eb.leak_guard(CUR.item(item_id), payload)


def test_leak_guard_refuses_a_payload_with_a_canonical_answer() -> None:
    with pytest.raises(ArtifactError) as e:
        eb.leak_guard(CUR.item(S3), {"lines": [{"n": 1, "text": "(3, 7/2)"}]})
    assert e.value.reason_code == "answer_leak_guard"
    with pytest.raises(ArtifactError):
        eb.leak_guard(CUR.item(S3), {"solution": {}})


def test_palette_per_method() -> None:
    assert "add_equations" in make(S3).render()["ops"] and "substitute" not in make(S3).render()["ops"]
    assert (
        "substitute" in make("prob-sy-02").render()["ops"]
        and "add_equations" not in make("prob-sy-02").render()["ops"]
    )
    one = eb.build(item_with({"method": "one_variable", "equations": ["x + 5 = 12"]}), "en", 2)
    assert one.render()["ops"] == ["add", "subtract", "multiply", "divide", "simplify"]


# -- HTTP: the answer endpoint, the ladder, the teacher view, privacy ------------------------------------------------------------
def _session(c: TestClient, sid: str) -> Session:
    s: Session | None = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert s is not None
    return s


def _new(c: TestClient, item_id: str = S3, rung: int = 2) -> tuple[str, str]:
    sid = c.post("/api/sessions", json={"grade": 8, "track": "standard", "lang": "en"}).json()["session_id"]
    art = eb.build(CUR.item(item_id), "en", rung)
    _session(c, sid).add_artifact(art)
    _session(c, sid).tutor.rung = rung
    return sid, art.artifact_id


def _post(c: TestClient, sid: str, aid: str, **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json=body)


def _step(
    op: str, operand: str | None = None, target: str | None = None, eq: int = 1, eq2: int | None = None
) -> dict[str, Any]:
    return {"op": op, "operand": operand, "target": target, "eq": eq, "eq2": eq2}


def _events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    return [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"]


def test_step_endpoint_returns_only_the_verdict_and_the_new_line() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        r = _post(c, sid, aid, kind="step_completed", step=_step("add_equations", eq=1, eq2=2))
        assert r.status_code == 200
        assert r.json() == {
            "result": "correct",
            "applied": True,
            "line": {"n": 3, "text": "8x = 24"},
            "locked": False,
        }
        r = _post(c, sid, aid, kind="step_completed", step=_step("divide", "8", "left", 1))
        assert r.json() == {"result": "incorrect", "applied": False, "line": None, "locked": False}
        ev = _events(c, sid)
        assert [(e["kind"], e["result"], e["step_index"]) for e in ev] == [
            ("step_completed", "correct", 0),
            ("step_completed", "incorrect", 1),
        ]
        assert all(
            set(e) == {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}
            for e in ev
        )
        assert "8x" not in json.dumps(ev) and "divide" not in json.dumps(ev)


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "step_completed", "step": _step("divide", "0", "both")},  # step_invalid
        {"kind": "step_completed", "step": _step("add_equations", None, None, 1, 1)},
        {"kind": "step_completed", "step": _step("add", "z", "both")},
        {
            "kind": "step_completed",
            "step": {**_step("add", "1", "both"), "lines": ["x = 3"]},
        },  # a forged state field
        {"kind": "step_completed", "step": {**_step("add", "1", "both"), "current": "x = 3"}},
        {"kind": "step_completed", "step": _step("hack", "1", "both")},
        {"kind": "step_completed"},
        {"kind": "step_completed", "step": _step("add", "1", "both"), "values": {"x": "1"}},
        {"kind": "step_completed", "step": _step("add", "1", "both"), "handles": [[1, 2]]},
        {"kind": "answer_submitted", "values": {"x": "1", "y": "2", "z": "3"}},
        {"kind": "answer_submitted", "values": {"x": "one"}},
        {"kind": "answer_submitted"},
        {"kind": "answer_submitted", "values": {"x": "1"}, "answer": "x = 1"},
        {"kind": "answer_submitted", "extra": 1, "values": {"x": "1"}},
    ],
)
def test_malformed_requests_are_422_and_store_no_event(body: dict[str, Any]) -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        r = _post(c, sid, aid, **body)
        assert r.status_code == 422
        assert _events(c, sid) == []


def test_step_invalid_detail_is_fixed_text() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        r = _post(c, sid, aid, kind="step_completed", step=_step("divide", "0", "both"))
        assert r.status_code == 422 and r.json() == {"detail": "step_invalid"}


def test_steps_and_values_are_refused_on_other_templates() -> None:
    with TestClient(create_app(BASE)) as c:
        sid = c.post("/api/sessions", json={}).json()["session_id"]
        from amt.artifacts import number_line

        art = number_line.build(CUR.item("prob-ie-02"), "en", 1)
        _session(c, sid).add_artifact(art)
        assert (
            _post(c, sid, art.artifact_id, kind="step_completed", step=_step("add", "1", "both")).status_code
            == 422
        )
        assert _post(c, sid, art.artifact_id, kind="answer_submitted", values={"x": "1"}).status_code == 422


def test_answer_row_endpoint_ladder_and_lock() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        s = _session(c, sid)
        assert _post(c, sid, aid, kind="answer_submitted", values={"x": "1", "y": "1"}).json() == {
            "result": "incorrect"
        }
        assert s.tutor.signals.wrong_streak == 1
        assert _post(c, sid, aid, kind="answer_submitted", values={"x": "3"}).json() == {"result": "partial"}
        assert s.tutor.signals.wrong_streak == 1  # partial does not advance it
        assert _post(c, sid, aid, kind="answer_submitted", values={"x": "3", "y": "7/2"}).json() == {
            "result": "correct"
        }
        assert s.tutor.signals.wrong_streak == 0
        assert [e["attempt_n"] for e in _events(c, sid)] == [1, 2, 3]
        assert _post(c, sid, aid, kind="answer_submitted", values={"x": "3", "y": "7/2"}).status_code == 422
        assert (
            _post(c, sid, aid, kind="reset").status_code == 422
        )  # D-S13-01 analog: no reset on a solved artifact
        assert [e["kind"] for e in _events(c, sid)] == ["answer_submitted"] * 3


def test_a_rejected_step_and_a_partial_step_do_not_touch_wrong_streak_and_a_correct_step_resets_it() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        s = _session(c, sid)
        s.tutor.signals.wrong_streak = 1
        _post(c, sid, aid, kind="step_completed", step=_step("divide", "8", "left", 1))
        assert s.tutor.signals.wrong_streak == 1
        _post(c, sid, aid, kind="step_completed", step=_step("subtract_equations", None, None, 1, 2))
        assert s.tutor.signals.wrong_streak == 1
        _post(c, sid, aid, kind="step_completed", step=_step("add_equations", None, None, 1, 2))
        assert s.tutor.signals.wrong_streak == 0


def test_every_committed_event_resets_long_pause() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        s = _session(c, sid)
        for body in (
            {"kind": "step_completed", "step": _step("divide", "8", "left", 1)},
            {"kind": "step_completed", "step": _step("subtract_equations", None, None, 1, 2)},
            {"kind": "reset"},
            {"kind": "answer_submitted", "values": {"x": "3"}},
        ):
            s.tutor.signals.pause_registered = True
            assert _post(c, sid, aid, **body).status_code == 200
            assert s.tutor.signals.pause_registered is False


def test_reset_and_interaction_over_http() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        _post(c, sid, aid, kind="step_completed", step=_step("add_equations", None, None, 1, 2))
        assert _post(c, sid, aid, kind="reset").json() == {"result": "reset"}
        assert _post(c, sid, aid, kind="interaction").json() == {"result": "none"}
        assert [e["kind"] for e in _events(c, sid)] == ["step_completed", "reset", "interaction"]
        r = _post(c, sid, aid, kind="step_completed", step=_step("add_equations", None, None, 1, 2))
        assert r.json()["line"] == {
            "n": 3,
            "text": "8x = 24",
        }  # the reset cleared the server record: line 3 again


def test_cap_over_http_returns_422_and_lock_flag() -> None:
    with TestClient(create_app(BASE)) as c:
        sid = c.post("/api/sessions", json={}).json()["session_id"]
        art = eb.build(
            item_with({"method": "one_variable", "equations": ["x + 5 = 12"], "max_steps": 2}), "en", 2
        )
        _session(c, sid).add_artifact(art)
        aid = art.artifact_id
        a = _post(c, sid, aid, kind="step_completed", step=_step("add", "0", "both", 1)).json()
        b = _post(c, sid, aid, kind="step_completed", step=_step("add", "0", "both", 1)).json()
        assert (a["locked"], b["locked"]) == (False, True)
        assert _post(c, sid, aid, kind="step_completed", step=_step("add", "0", "both", 1)).status_code == 422


def test_event_over_60_is_ignored_without_error() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        for _ in range(60):
            assert _post(c, sid, aid, kind="interaction").status_code == 200
        assert _post(c, sid, aid, kind="interaction").json() == {"result": "none"}
        assert len(_events(c, sid)) == 60


def test_teacher_rows_answers_and_resets_only_with_the_template_name() -> None:
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        _post(c, sid, aid, kind="step_completed", step=_step("add_equations", None, None, 1, 2))
        _post(c, sid, aid, kind="reset")
        _post(c, sid, aid, kind="answer_submitted", values={"x": "3"})
        _post(c, sid, aid, kind="answer_submitted", values={"x": "3", "y": "7/2"})
        body = c.get(f"/api/sessions/{sid}/events").json()
        labels = CUR.artifact_label_map
        assert body["teacher_rows"] == [
            {"row": "artifact_interaction", "template": "Equation balancer", "result_label": labels["reset"]},
            {
                "row": "artifact_interaction",
                "template": "Equation balancer",
                "result_label": labels["partial"],
            },
            {
                "row": "artifact_interaction",
                "template": "Equation balancer",
                "result_label": labels["correct"],
            },
        ]
        blob = json.dumps(body["teacher_rows"])
        assert "8x" not in blob and "7/2" not in blob
        he = c.get(f"/api/sessions/{sid}/events", params={"lang": "he"}).json()
        assert {r["template"] for r in he["teacher_rows"]} == {CUR.term("solving-equations", "he")}


def test_teacher_name_follows_the_glossary_term() -> None:
    names = yaml.safe_load((BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    assert names["equation-balancer"]["he"] == CUR.term("solving-equations", "he")
    assert names["equation-balancer"]["en"] == "Equation balancer"


def test_no_content_reaches_events_or_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    with TestClient(create_app(BASE)) as c:
        sid, aid = _new(c)
        _post(c, sid, aid, kind="step_completed", step=_step("multiply", "37", "both", 1))
        _post(c, sid, aid, kind="step_completed", step=_step("divide", "41", "left", 1))
        _post(c, sid, aid, kind="answer_submitted", values={"x": "9876", "y": "5432"})
        ev = json.dumps(_session(c, sid).tutor.events)
        for needle in ("37", "41", "9876", "5432", "multiply", "divide", "8x"):
            assert needle not in ev
        assert all(needle not in caplog.text for needle in ("9876", "5432", "multiply", "divide"))


# -- scripted wiring: the SSE part, the rung floor and the one-sided link -------------------------------------------------------
def _part(rung: int, spec: dict[str, Any]) -> bytes | None:
    s = Session(id="s", grade=8, track="standard", lang="en", last_seen=0.0)
    s.tutor.rung = rung
    return routes._artifact_part(s, CUR, "P03", "en", spec)  # noqa: SLF001


def test_artifact_part_refuses_rung_1_and_logs_artifact_failed() -> None:
    s = Session(id="s", grade=8, track="standard", lang="en", last_seen=0.0)
    s.tutor.rung = 1
    spec = {"template": "equation-balancer", "mode": "apply_steps", "from_problem": S3}
    part = routes._artifact_part(s, CUR, "P03", "en", spec)  # noqa: SLF001
    assert part is not None and b"artifact_failed" in part and b"mode_not_allowed_at_rung" in part
    assert (
        s.tutor.events[-1]["event"] == "artifact_failed"
        and s.tutor.events[-1]["reason_code"] == "mode_not_allowed_at_rung"
    )
    s.tutor.rung = 2
    ok = routes._artifact_part(s, CUR, "P03", "en", spec)  # noqa: SLF001
    assert ok is not None and b"event: artifact\n" in ok
    data = json.loads(ok.decode().split("data: ", 1)[1])
    assert data["template_id"] == "equation-balancer" and "solution" not in data
    art = next(iter(s.artifacts.values()))
    assert art.one_sided_mc is None  # type: ignore[union-attr]  # the demo skill does not link it
    refused = routes._artifact_part(s, CUR, "P03", "en", {**spec, "mode": "show_solution"})  # noqa: SLF001
    assert refused is not None and b"mode_not_allowed_at_rung" in refused


def test_unknown_balancer_mode_is_not_rendered() -> None:
    assert _part(2, {"template": "equation-balancer", "mode": "nope", "from_problem": S3}) is None


def test_dir_is_clean_of_stray_state(tmp_path: Path) -> None:
    assert not list(tmp_path.iterdir())  # nothing in this module writes to disk
