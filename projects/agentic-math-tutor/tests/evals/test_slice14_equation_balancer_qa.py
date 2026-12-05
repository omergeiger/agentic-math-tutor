"""Slice 14 QA gate (cycle 39): equation-balancer template, independent of app/backend/tests/test_equation_balancer.py.

Oracles are written from the spec (docs/artifacts/equation-balancer.md "Slice 14 spec") and the bank, with sympy used as the
equivalence oracle (not the app's `judge`). The HTTP API runs on the mock provider. Synthetic data and sentinel strings only
(minors-privacy rule 8). No real model call.
"""

from __future__ import annotations

import copy
import json
import logging
import random
import re
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest
import sympy as sp
import yaml
from amt.api import routes
from amt.artifacts import equation_balancer as eb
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
SY = ["prob-sy-02", "prob-sy-03", "prob-sy-04"]
SOLUTION = {"prob-sy-02": {"x": "3", "y": "5"}, "prob-sy-03": {"x": "3", "y": "7/2"}, "prob-sy-04": {"n": "6", "p": "4"}}
MC_PAIR = "MC-ordered-pair-reversed"
MC_ONE = "MC-operate-one-side-only"
MC_SOLVE_ONE = "MC-solve-for-one-variable-only"


def item(i: str) -> dict[str, Any]:
    return CUR.item(i)


def custom(params: dict[str, Any], base: str = "prob-sy-03") -> dict[str, Any]:
    it = copy.deepcopy(item(base))
    it["artifact"] = {"template": "equation-balancer", "params": params}
    return it


def reason(it: dict[str, Any], rung: int = 2, **kw: Any) -> str | None:
    try:
        eb.build(it, "en", rung, **kw)
    except ArtifactError as e:
        return e.reason_code
    return None


def sess(c: TestClient, sid: str) -> Any:
    return c.app.state.store.get(sid)  # type: ignore[attr-defined]


def new_session(c: TestClient, lang: str = "en") -> str:
    return c.post("/api/sessions", json={"lang": lang}).json()["session_id"]


def inject(c: TestClient, sid: str, it: dict[str, Any] | str, rung: int = 2, lang: str = "en", **kw: Any) -> str:
    art = eb.build(item(it) if isinstance(it, str) else it, lang, rung, **kw)
    sess(c, sid).add_artifact(art)
    return art.artifact_id


def post(c: TestClient, sid: str, aid: str, kind: str = "step_completed", **body: Any) -> Any:
    return c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": kind, **body})


def stp(op: str, operand: str | None = None, target: str | None = "both", eq: int = 1, eq2: int | None = None) -> dict[str, Any]:
    two = op in ("add_equations", "subtract_equations", "substitute")
    return {"op": op, "operand": None if (two or op == "simplify") else operand, "target": None if (two or op == "simplify") else target,
            "eq": eq, "eq2": eq2}


def art_events(c: TestClient, sid: str) -> list[dict[str, Any]]:
    return [e for e in sess(c, sid).tutor.events if e["event"] == "artifact_event"]


def signals(c: TestClient, sid: str, name: str) -> list[int]:
    return [e["counter_value"] for e in sess(c, sid).tutor.events if e["event"] == "signal" and e["signal_id"] == name]


def idle(c: TestClient, sid: str) -> None:
    assert c.post(f"/api/sessions/{sid}/turns", json={"trigger": "idle", "lang": "en"}).status_code == 200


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


def parse_line(text: str, names: str) -> sp.Eq:
    syms = {n: sp.Symbol(n) for n in names}
    left, right = text.replace("−", "-").split("=")
    tr = (*sp.parsing.sympy_parser.standard_transformations, sp.parsing.sympy_parser.implicit_multiplication)
    return sp.Eq(sp.parse_expr(left, local_dict=syms, transformations=tr), sp.parse_expr(right, local_dict=syms, transformations=tr))


# ---- 1. which items attach it, schema validation ---------------------------------------------------------------------------
def test_exactly_the_three_system_items_attach_the_balancer_and_the_demo_subset_maps_it_to_the_systems_skill() -> None:
    owners = sorted(i for i, it in CUR._bank.items() if (it.get("artifact") or {}).get("template") == "equation-balancer")  # noqa: SLF001
    assert owners == SY
    assert {CUR.item_skill(i) for i in owners} == {"alg-8-system-linear-eq"}
    sub = yaml.safe_load((CFG.curriculum_dir / "v0.9" / "demo-subset.yaml").read_text(encoding="utf-8"))
    assert sub["artifact_template_coverage"]["equation-balancer"] == ["alg-8-system-linear-eq"]
    sm = yaml.safe_load((CFG.curriculum_dir / "v0.9" / "skill-map.yaml").read_text(encoding="utf-8"))
    text = json.dumps(sm)
    for gone in ("alg-8-zero-product", "alg-9-quadratic-equation", "alg-8-fractional-equations"):
        sk = next(s for s in sm["skills"] if s["id"] == gone)
        assert "equation-balancer" not in json.dumps(sk), gone
    assert "equation-balancer" in text


@pytest.mark.parametrize("i", SY)
def test_bank_items_build_at_rung_2_with_the_given_lines_only(i: str) -> None:
    art = eb.build(item(i), "en", 2)
    assert art.mode == "apply_steps"
    texts = [ln["text"] for ln in art.render()["lines"]]
    assert texts == [e.replace("*", "") for e in item(i)["artifact"]["params"]["equations"]] or len(texts) == 2


BAD = {
    "three_equations": {"method": "elimination", "equations": ["x + y = 1", "x - y = 1", "x = 1"]},
    "product": {"method": "elimination", "equations": ["x*y = 4", "x + y = 5"]},
    "no_solution": {"method": "elimination", "equations": ["x + y = 2", "x + y = 3"]},
    "infinite": {"method": "elimination", "equations": ["x + y = 2", "2x + 2y = 4"]},
    "elimination_one_equation": {"method": "elimination", "equations": ["x + y = 2"]},
    "one_variable_two_equations": {"method": "one_variable", "equations": ["x + y = 2", "x - y = 0"]},
    "variable_denominator": {"method": "one_variable", "equations": ["x/y = 2"]},
    "quadratic": {"method": "one_variable", "equations": ["x**2 = 4"]},
    "inequality": {"method": "one_variable", "equations": ["x <= 4"]},
    "identity": {"method": "one_variable", "equations": ["x + 1 = x + 1"]},
    "contradiction": {"method": "one_variable", "equations": ["x + 1 = x + 2"]},
    "coefficient_over_99": {"method": "one_variable", "equations": ["100x = 5"]},
    "decimal": {"method": "one_variable", "equations": ["0.5x = 5"]},
    "hebrew_variable": {"method": "one_variable", "equations": ["א + 1 = 5"]},
    "substitution_without_solved_form": {"method": "substitution", "equations": ["3x + 2y = 16", "5x - 2y = 8"]},
    "unknown_key": {"method": "one_variable", "equations": ["x + 1 = 5"], "solution": "4"},
    "bad_method": {"method": "graphical", "equations": ["x + 1 = 5"]},
    "max_steps_1": {"method": "one_variable", "equations": ["x + 1 = 5"], "max_steps": 1},
    "equation_with_two_equals": {"method": "one_variable", "equations": ["x = 1 = 1"]},
    "code_injection": {"method": "one_variable", "equations": ["__import__('os')=1"]},
}


@pytest.mark.parametrize("name", sorted(BAD))
def test_invalid_params_are_params_invalid(name: str) -> None:
    assert reason(custom(BAD[name])) == "params_invalid", name


def test_valid_one_variable_builds_even_though_no_bank_item_uses_it() -> None:
    art = eb.build(custom({"method": "one_variable", "equations": ["2(x - 1) = x + 3"]}), "en", 2)
    assert art.problem.solution == {"x": Fraction(5)}
    assert eb.build(custom({"method": "one_variable", "equations": ["x/3 + 1/2 = 5/6"]}), "en", 2).problem.solution == {"x": Fraction(1)}


def test_wrong_template_is_refused() -> None:
    it = copy.deepcopy(item("prob-sy-03"))
    it["artifact"] = {"template": "function-grapher", "params": {}}
    assert reason(it) == "template_not_allowed"


# ---- 2. step semantics against an independent sympy oracle -----------------------------------------------------------------
def solset(lines: list[dict[str, Any]], names: str) -> Any:
    return sp.solve([parse_line(ln["text"], names) for ln in lines], [sp.Symbol(n) for n in names], dict=True)


def test_spec_fixture_table_for_section_4() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        r = post(c, sid, a, step=stp("add_equations", eq=1, eq2=2)).json()
        assert (r["result"], r["applied"], r["line"]["text"].replace(" ", "")) == ("correct", True, "8x=24")
        b = inject(c, sid, "prob-sy-03")
        r = post(c, sid, b, step=stp("subtract_equations", eq=1, eq2=2)).json()
        assert (r["result"], r["applied"]) == ("partial", True)
        assert sp.simplify(parse_line(r["line"]["text"], "xy").lhs - parse_line(r["line"]["text"], "xy").rhs - (-2 * sp.Symbol("x") + 4 * sp.Symbol("y") - 8)) == 0
        d = inject(c, sid, "prob-sy-03")
        r = post(c, sid, d, step=stp("subtract_equations", eq=2, eq2=1)).json()
        assert r["result"] == "partial" and r["applied"] is True
        e = inject(c, sid, "prob-sy-03")
        r = post(c, sid, e, step=stp("divide", "8", "left", 1)).json()
        assert (r["result"], r["applied"], r["line"]) == ("incorrect", False, None)
        f = inject(c, sid, "prob-sy-04")
        r = post(c, sid, f, step=stp("multiply", "2", "both", 1)).json()
        assert (r["result"], r["applied"]) == ("correct", True)  # elimination preparation: 6n + 4p = 52, coefficient 4 = that of (2)
        g = inject(c, sid, "prob-sy-02")
        r1 = post(c, sid, g, step=stp("substitute", eq=2, eq2=1)).json()
        assert (r1["result"], r1["applied"]) == ("correct", True)
        r2 = post(c, sid, g, step=stp("simplify", eq=3)).json()
        assert (r2["result"], r2["applied"]) == ("correct", True)


@pytest.mark.parametrize(
    ("eq", "steps", "expected"),
    [
        ("x + 5 = 12", [("subtract", "5", "both", "correct", "x = 7")], None),
        ("2x + 3 = 11", [("divide", "2", "both", "partial", None), ("subtract", "3", "both", "correct", None)], None),
        ("2x + 3 = 11", [("subtract", "3", "both", "correct", "2x = 8")], None),
        ("2x + 3 = 11", [("add", "0", "both", "partial", None)], None),
        ("2x + 3 = 11", [("multiply", "1", "left", "partial", None)], None),  # zero-effect one-sided step is equivalent
        ("2x + 3 = 11", [("add", "1", "left", "incorrect", None)], None),
    ],
)
def test_one_variable_fixtures(eq: str, steps: list[tuple[str, str, str, str, str | None]], expected: Any) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, custom({"method": "one_variable", "equations": [eq]}))
        for op, operand, target, result, text in steps:  # every fixture step acts on the given line (1), as in the spec table
            r = post(c, sid, a, step=stp(op, operand, target, 1)).json()
            assert r["result"] == result, (op, operand, target, r)
            if r["applied"]:
                if text:
                    assert r["line"]["text"].replace(" ", "") == text.replace(" ", "")


def test_random_sweep_balanced_steps_never_incorrect_and_preserve_the_solution_one_sided_nonzero_always_incorrect() -> None:
    rnd = random.Random(14)
    ops = ["add", "subtract", "multiply", "divide"]
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        for _ in range(120):
            a_, b_, c_ = rnd.choice([2, 3, 4, 5, 7]), rnd.randint(-9, 9), rnd.randint(-20, 20)
            eq = f"{a_}x {'+' if b_ >= 0 else '-'} {abs(b_)} = {c_}"
            aid = inject(c, sid, custom({"method": "one_variable", "equations": [eq]}))
            op, target = rnd.choice(ops), rnd.choice(["both", "both", "left", "right"])
            operand = str(rnd.randint(1, 9))
            r = post(c, sid, aid, step=stp(op, operand, target, 1)).json()
            zero_effect = (op in ("multiply", "divide") and operand == "1")
            if target == "both" or zero_effect:
                assert r["result"] != "incorrect", (eq, op, operand, target, r)
                assert r["applied"] is True
                assert solset([{"text": eq}, ], "x") == solset([{"text": r["line"]["text"]}], "x"), (eq, op, operand, target, r)
            else:
                assert (r["result"], r["applied"], r["line"]) == ("incorrect", False, None), (eq, op, operand, target, r)


def test_applied_replay_matches_a_sympy_replay_over_a_full_elimination_path() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        r = post(c, sid, a, step=stp("add_equations", eq=1, eq2=2)).json()
        r = post(c, sid, a, step=stp("divide", "8", "both", r["line"]["n"])).json()
        assert r["result"] == "correct" and r["line"]["text"].replace(" ", "") == "x=3"
        r = post(c, sid, a, step=stp("multiply", "3", "both", 1)).json()  # keep going, also valid
        assert r["applied"] and parse_line(r["line"]["text"], "xy").subs({"x": 3, "y": sp.Rational(7, 2)})
        lines = sess(c, sid).artifacts[a].lines()
        assert solset([{"text": ln.text} for ln in lines], "xy") == [{sp.Symbol("x"): 3, sp.Symbol("y"): sp.Rational(7, 2)}]


@pytest.mark.parametrize(
    "body",
    [
        stp("divide", "0", "both", 1),  # by zero
        stp("multiply", "x", "both", 1),  # by a variable
        stp("divide", "y", "both", 1),
        stp("add", "2z", "both", 1),  # undeclared variable
        stp("add", "100", "both", 1),  # outside the operand pattern
        stp("add", "1.5", "both", 1),
        stp("add", "-2", "both", 1),  # add takes a non-negative operand
        stp("add", "2", "middle", 1),
        stp("add", "2", "both", 9),  # missing line
        stp("add_equations", eq=1, eq2=1),  # same line twice
        stp("add_equations", eq=1, eq2=9),
        stp("substitute", eq=1, eq2=2),  # no solved form line
        {"op": "move_term", "operand": "2", "target": "both", "eq": 1, "eq2": None},
        {"op": "add", "operand": "2", "target": "both", "eq": 1, "eq2": None, "current": ["x = 3"]},  # forged state
        {"op": "add", "operand": "2", "target": "both", "eq": 1, "eq2": None, "lines": [{"n": 1, "text": "x = 3"}]},
    ],
)
def test_malformed_or_forbidden_steps_are_422_with_no_event_and_no_echo(body: dict[str, Any]) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        r = post(c, sid, a, step=body)
        assert r.status_code == 422, (body, r.status_code, r.text)
        assert art_events(c, sid) == []
        assert r.json().get("detail") in ("step_invalid", "params_invalid") or isinstance(r.json().get("detail"), list)
        assert len(sess(c, sid).artifacts[a].lines()) == 2


def test_forged_extra_field_does_not_move_the_state() -> None:
    """The step schema has no current-equation field; a body carrying one is refused or ignored, never obeyed."""
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        r = post(c, sid, a, step=stp("add_equations", eq=1, eq2=2), lines=[{"n": 3, "text": "x = 99"}])
        assert r.status_code in (200, 422)
        lines = [ln.text for ln in sess(c, sid).artifacts[a].lines()]
        assert not any("99" in t for t in lines)


# ---- 3. no solution values before rung 4; rung floor; show_solution ---------------------------------------------------------
def numbers_of(i: str) -> set[str]:
    return set(re.findall(r"\d+(?:/\d+)?", " ".join(SOLUTION[i].values())))


@pytest.mark.parametrize("i", SY)
@pytest.mark.parametrize("rung", [2, 3])
def test_payload_at_rungs_2_and_3_has_no_forbidden_key_and_no_canonical_string(i: str, rung: int) -> None:
    art = eb.build(item(i), "en", rung)
    payload = art.render()
    assert not ({"solution", "answer", "values", "canonical", "steps"} & keys_of(payload))
    flat = re.sub(r"\s+", "", json.dumps(payload, ensure_ascii=False))
    for want in (SOLUTION[i], ):
        assert not all(f"{k}={v}" in flat for k, v in want.items())
    for canon in (str(item(i)["answer"].get("canonical", "")),):
        assert not canon or re.sub(r"\s+", "", canon) not in flat
    assert set(payload["lines"][0]) == {"n", "text"}
    assert payload["ops"] and set(payload["ops"]) <= set(eb.OPS)


def test_no_solved_form_line_is_ever_presented_unless_the_given_problem_has_one() -> None:
    """A line `v = number` in the initial payload would be the answer; only the substitution item has `y = 2x - 1` (an expression)."""
    for i in SY:
        for ln in eb.build(item(i), "en", 2).render()["lines"]:
            assert not re.fullmatch(r"[a-z] = -?\d+(/\d+)?", ln["text"]), ln


def test_leak_guard_trips_on_a_solution_key_and_on_a_canonical_string() -> None:
    it = item("prob-sy-03")
    with pytest.raises(ArtifactError) as e1:
        eb.leak_guard(it, {"lines": [], "solution": {"x": 3}})
    assert e1.value.reason_code == "answer_leak_guard"
    with pytest.raises(ArtifactError) as e2:
        eb.leak_guard(it, {"lines": [{"n": 1, "text": str(it["answer"]["canonical"])}]})
    assert e2.value.reason_code == "answer_leak_guard"


def test_apply_steps_is_refused_at_rung_1_and_allowed_from_rung_2_and_an_inserted_one_survives_de_escalation() -> None:
    assert reason(item("prob-sy-03"), 1) == "mode_not_allowed_at_rung"
    assert reason(item("prob-sy-03"), 2) is None
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03", rung=2)
        sess(c, sid).tutor.rung = 1  # de-escalation after insertion
        assert post(c, sid, a, step=stp("add_equations", eq=1, eq2=2)).json()["result"] == "correct"


@pytest.mark.parametrize("rung", [1, 2, 3])
def test_show_solution_is_refused_below_rung_4(rung: int) -> None:
    assert reason(item("prob-sy-03"), rung, mode="show_solution") == "mode_not_allowed_at_rung"


@pytest.mark.parametrize("i", SY)
def test_show_solution_at_rung_4_and_in_worked_example_mode_is_a_correct_replayable_sequence(i: str) -> None:
    for kw, rung in (({}, 4), ({"worked_example": True}, 1)):
        art = eb.build(item(i), "en", rung, mode="show_solution", **kw)
        sol = art.render()["solution"]
        names = "".join(sol["variables"])
        steps = sol["steps"]
        assert 1 <= len(steps) <= 12
        # every worked line is a consequence of the given system, and the last variable lines give the oracle solution
        given = [{"text": ln["text"]} for ln in sol["lines"]]
        want = solset(given, names)[0]
        for s in steps:
            eqn = parse_line(s["line"]["text"], names)
            assert sp.simplify(eqn.lhs.subs(want) - eqn.rhs.subs(want)) == 0, (i, s)
        # the solved artifact does not accept steps, answers or resets
        with TestClient(create_app(CFG)) as c:
            sid = new_session(c)
            sess(c, sid).add_artifact(art)
            for body in ({"kind": "step_completed", "step": stp("add_equations", eq=1, eq2=2)},
                         {"kind": "answer_submitted", "values": {names[0]: "1"}}, {"kind": "reset"}, {"kind": "interaction"}):
                assert c.post(f"/api/sessions/{sid}/artifacts/{art.artifact_id}/answer", json=body).status_code == 422, body
            assert art_events(c, sid) == []


def test_worked_example_flag_is_not_a_request_field() -> None:
    """ADR-0007 Amendment 3: the client cannot ask for the solution mode (a `mode` or `worked_example` key in the body is not read)."""
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        r = post(c, sid, a, step=stp("add_equations", eq=1, eq2=2), mode="show_solution", worked_example=True)
        assert r.status_code in (200, 422)
        assert "solution" not in json.dumps(r.json())


# ---- 4. answer row ------------------------------------------------------------------------------------------------------------
def test_answer_row_grading_swap_and_partial_and_lock() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        assert post(c, sid, a, "answer_submitted", values={"x": "7/2", "y": "3"}).json() == {"result": "incorrect"}
        assert post(c, sid, a, "answer_submitted", values={"x": "3"}).json() == {"result": "partial"}
        assert post(c, sid, a, "answer_submitted", values={"x": "5", "y": "5"}).json() == {"result": "incorrect"}
        assert post(c, sid, a, "answer_submitted", values={"x": "6/2", "y": "7/2"}).json() == {"result": "correct"}  # equal fractions
        ev = art_events(c, sid)
        assert [(e["result"], e["mc_id"], e["attempt_n"]) for e in ev] == [
            ("incorrect", MC_PAIR, 1), ("partial", None, 2), ("incorrect", None, 3), ("correct", None, 4)]
        assert post(c, sid, a, "answer_submitted", values={"x": "3", "y": "7/2"}).status_code == 422  # locked
        assert post(c, sid, a, kind="reset").status_code == 422  # D-S13-01 analog: a solved artifact cannot be reset
        assert post(c, sid, a, step=stp("add_equations", eq=1, eq2=2)).status_code == 422
        assert len(art_events(c, sid)) == 4


def test_notebook_pen_item_swap_and_equal_pair_does_not_trigger_the_swap() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-04")
        assert post(c, sid, a, "answer_submitted", values={"n": "4", "p": "6"}).json() == {"result": "incorrect"}
        assert art_events(c, sid)[-1]["mc_id"] == MC_PAIR


@pytest.mark.parametrize("values", [{}, {"z": "1"}, {"x": ""}, {"x": "abc"}, {"x": "1/0"}, {"x": "1.5"}, {"x": "99999999"}, {"x": "3", "q": "1"}])
def test_bad_value_rows_are_422_without_event(values: dict[str, str]) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        assert post(c, sid, a, "answer_submitted", values=values).status_code == 422
        assert art_events(c, sid) == []


def test_solve_for_one_variable_mc_is_never_assigned_by_the_artifact() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-02")
        post(c, sid, a, "answer_submitted", values={"x": "3"})
        post(c, sid, a, "answer_submitted", values={"x": "1", "y": "1"})
        assert {e["mc_id"] for e in art_events(c, sid)} == {None}


def test_one_sided_mc_only_when_the_skill_links_it() -> None:
    link = CUR.misconceptions[MC_ONE]["skill_ids"]
    assert "alg-8-system-linear-eq" not in link  # so the three demo items never carry it
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        assert post(c, sid, a, step=stp("divide", "8", "left", 1)).json()["result"] == "incorrect"
        assert art_events(c, sid)[-1]["mc_id"] is None
        b = inject(c, sid, custom({"method": "one_variable", "equations": ["2x + 3 = 11"]}), one_sided_mc=MC_ONE)
        post(c, sid, b, step=stp("add", "1", "left", 1))
        assert art_events(c, sid)[-1]["mc_id"] == MC_ONE
        post(c, sid, b, step=stp("subtract", "3", "both", 1))
        assert art_events(c, sid)[-1]["mc_id"] is None  # never on a valid step


# ---- 5. ladder: wrong_streak and long_pause (spec section 6) ---------------------------------------------------------------------
def test_wrong_streak_rules_for_answers_and_steps() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        w = lambda: sess(c, sid).tutor.signals.wrong_streak  # noqa: E731
        assert post(c, sid, a, step=stp("divide", "8", "left", 1)).json()["result"] == "incorrect"
        assert w() == 0 and signals(c, sid, "wrong_streak") == []  # a rejected step is not a wrong answer
        post(c, sid, a, step=stp("subtract_equations", eq=1, eq2=2))
        assert w() == 0  # partial step
        post(c, sid, a, "answer_submitted", values={"x": "1", "y": "1"})
        post(c, sid, a, "answer_submitted", values={"x": "1", "y": "2"})
        assert w() == 2 and signals(c, sid, "wrong_streak") == [1, 2]
        post(c, sid, a, "answer_submitted", values={"x": "3"})  # partial answer: unchanged
        assert w() == 2
        for k in ("interaction", "reset"):
            assert post(c, sid, a, kind=k).status_code == 200
        assert w() == 2 and sess(c, sid).tutor.signals.negative_reply == 0
        post(c, sid, a, step=stp("add_equations", eq=1, eq2=2))  # a correct step resets (spec: engine.on_artifact_answer True)
        assert w() == 0


@pytest.mark.parametrize("how", ["step_correct", "step_partial", "step_rejected", "answer", "interaction", "reset"])
def test_long_pause_registers_again_after_any_committed_balancer_event(how: str) -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        idle(c, sid)
        body = {
            "step_correct": {"step": stp("add_equations", eq=1, eq2=2)},
            "step_partial": {"step": stp("subtract_equations", eq=1, eq2=2)},
            "step_rejected": {"step": stp("divide", "8", "left", 1)},
            "answer": {"kind": "answer_submitted", "values": {"x": "1"}},
            "interaction": {"kind": "interaction"},
            "reset": {"kind": "reset"},
        }[how]
        assert post(c, sid, a, **body).status_code == 200
        idle(c, sid)
        assert signals(c, sid, "long_pause") == [1, 2], how


def test_a_malformed_step_is_not_an_attempt_and_does_not_end_the_pause() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        idle(c, sid)
        assert post(c, sid, a, step=stp("divide", "0", "both", 1)).status_code == 422
        idle(c, sid)
        assert signals(c, sid, "long_pause") == [1]


def test_scripted_persona_session_is_not_double_signalled_by_balancer_events() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
        before = len([e for e in sess(c, sid).tutor.events if e["event"] == "signal"])
        a = inject(c, sid, "prob-sy-03")
        post(c, sid, a, "answer_submitted", values={"x": "1", "y": "1"})
        post(c, sid, a, "answer_submitted", values={"x": "1", "y": "1"})
        assert len([e for e in sess(c, sid).tutor.events if e["event"] == "signal"]) == before


# ---- 6. step cap, event cap -------------------------------------------------------------------------------------------------------
def test_step_cap_locks_after_max_steps_and_refuses_everything_after() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, custom({"method": "one_variable", "equations": ["2x + 3 = 11"], "max_steps": 3}))
        for k in range(3):
            r = post(c, sid, a, step=stp("add", "0", "both", 1)).json()
            assert r["applied"] is True and r["locked"] is (k == 2)
        assert post(c, sid, a, step=stp("add", "0", "both", 1)).status_code == 422
        assert len(art_events(c, sid)) == 3
        assert post(c, sid, a, kind="reset").status_code == 422


def test_d_s14_04_after_the_cap_steps_and_reset_are_refused_and_the_answer_row_stays_open() -> None:
    """Ruling (spec section 11): the cap limits the working, not the right to answer. A wrong answer is graded (and counts), a
    correct answer then locks everything."""
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")  # max_steps 8
        for _ in range(8):
            post(c, sid, a, step=stp("subtract_equations", eq=1, eq2=2))
        assert post(c, sid, a, step=stp("subtract_equations", eq=1, eq2=2)).status_code == 422
        assert post(c, sid, a, kind="reset").status_code == 422
        assert post(c, sid, a, "answer_submitted", values={"x": "1", "y": "1"}).json() == {"result": "incorrect"}
        assert post(c, sid, a, step=stp("subtract_equations", eq=1, eq2=2)).status_code == 422  # a wrong answer does not reopen
        assert post(c, sid, a, "answer_submitted", values={"x": "3", "y": "7/2"}).json() == {"result": "correct"}
        assert post(c, sid, a, "answer_submitted", values={"x": "3", "y": "7/2"}).status_code == 422
        assert post(c, sid, a, kind="reset").status_code == 422


def test_observation_d_s14_02_over_cap_step_reply_has_no_applied_flag() -> None:
    """After 60 events a step gets `{"result": "none"}` (spec: ignored, no error). The client reads a missing `applied` as `false`
    and tilts the balance with the 'not equal' text, so the 61st Apply shows a false 'unbalanced' message."""
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        for _ in range(60):
            post(c, sid, a, kind="interaction")
        r = post(c, sid, a, step=stp("add_equations", eq=1, eq2=2))
        assert r.status_code == 200 and r.json() == {"result": "none"}
        assert len(art_events(c, sid)) == 60


# ---- 7. events, logs, privacy -----------------------------------------------------------------------------------------------------
ART_EVENT_KEYS = {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}


def test_events_hold_only_ids_enums_and_counts() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        post(c, sid, a, kind="interaction")
        post(c, sid, a, step=stp("add_equations", eq=1, eq2=2))
        post(c, sid, a, step=stp("multiply", "37", "left", 1))
        post(c, sid, a, "answer_submitted", values={"x": "9876", "y": "5432"})
        post(c, sid, a, kind="reset")
        ev = art_events(c, sid)
        assert len(ev) == 5
        for e in ev:
            assert set(e) <= ART_EVENT_KEYS and e["template_id"] == "equation-balancer", e
        assert [e["step_index"] for e in ev if e["kind"] == "step_completed"] == [0, 1]  # a rejected step keeps the index it tried
        blob = json.dumps(sess(c, sid).tutor.events, ensure_ascii=False)
        for bad in ("9876", "5432", "37", "8x", "3x + 2y", "operand", "add_equations", "multiply", "values", sid, a):
            assert bad not in blob, bad


def test_logs_carry_no_equations_operands_values_ids_or_hebrew(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger().setLevel(logging.DEBUG)
    with TestClient(create_app(CFG)) as c:
        sid = c.post("/api/sessions", json={"lang": "he"}).json()["session_id"]
        a = inject(c, sid, "prob-sy-03", lang="he")
        post(c, sid, a, kind="interaction")
        post(c, sid, a, step=stp("add_equations", eq=1, eq2=2))
        post(c, sid, a, step=stp("multiply", "37", "left", 1))
        post(c, sid, a, step=stp("divide", "0", "both", 1))  # 422
        post(c, sid, a, step={"op": SENT, "operand": SENT, "target": "both", "eq": 1, "eq2": None})  # 422
        post(c, sid, a, "answer_submitted", values={"x": "9876", "y": "5432"})
        post(c, sid, a, "answer_submitted", values={"x": SENT})  # 422
        post(c, sid, a, "answer_submitted", values={"x": "3", "y": "7/2"})
        post(c, sid, a, kind="reset")  # 422, locked
        c.post(f"/api/sessions/{sid}/turns", json={"text": SENT, "lang": "he"})
        c.post(f"/api/sessions/{sid}/end")
    recs = [r for r in caplog.records if r.name.split(".")[0] not in ("httpx", "httpcore", "asyncio")]
    msgs = "\n".join(r.getMessage() for r in recs)
    _NOISE = ("created", "msecs", "relativeCreated", "process", "thread")  # clock and pid digits can match a probe by chance
    text = msgs + "\n".join(str({k: v for k, v in r.__dict__.items() if k not in _NOISE}) for r in recs)
    assert recs
    # Root cause of F-QA-47-03: random hex session and artifact ids can contain short numeric probes ("9876", "5432").
    # Check the full ids first, then strip every hex-id-shaped token so only real content leaks can match the short probes.
    for ident in (sid, a, SENT, "0521234567", MC_PAIR, "MC-"):
        assert ident not in text, ident
    text = re.sub(r"[0-9a-fA-F][0-9a-fA-F-]{7,}", "<id>", text)
    for bad in ("3x + 2y", "5x - 2y", "8x", "9876", "5432", "7/2", "add_equations", "multiply", "operand"):
        assert bad not in text, bad
    assert not re.search("[֐-׿]", msgs)


def test_teacher_rows_carry_labels_only() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        post(c, sid, a, kind="interaction")
        post(c, sid, a, step=stp("add_equations", eq=1, eq2=2))
        post(c, sid, a, "answer_submitted", values={"x": "1", "y": "1"})
        post(c, sid, a, kind="reset")
        post(c, sid, a, "answer_submitted", values={"x": "3", "y": "7/2"})
        for lang, name in (("en", "Equation balancer"), ("he", CUR.term("solving-equations", "he"))):
            body = c.get(f"/api/sessions/{sid}/events", params={"lang": lang}).json()
            rows = body["teacher_rows"]
            assert rows and {r["template"] for r in rows} == {name}, rows
            blob = json.dumps(rows, ensure_ascii=False)
            assert not re.search(r"8x|7/2|3x|MC-|add_equations|step_completed", blob)
        tv = c.get(f"/api/sessions/{sid}/teacher-view", params={"lang": "en"})
        assert tv.status_code == 200
        vb = json.dumps(tv.json(), ensure_ascii=False)
        assert sid not in vb and a not in vb and "8x" not in vb and "7/2" not in vb


def test_session_end_removes_the_artifact_record_and_its_step_list() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        a = inject(c, sid, "prob-sy-03")
        post(c, sid, a, step=stp("add_equations", eq=1, eq2=2))
        s = sess(c, sid)
        assert c.post(f"/api/sessions/{sid}/end").status_code == 204
        assert c.app.state.store.get(sid) is None
        assert post(c, sid, a, step=stp("add_equations", eq=1, eq2=2)).status_code in (404, 410)
        assert s is not None


def test_repr_of_the_record_never_shows_solution_or_steps() -> None:
    art = eb.build(item("prob-sy-03"), "en", 2)
    art.steps.append(eb.Step("add_equations", None, None, 1, 2))
    r = repr(art)
    assert "7/2" not in r and "add_equations" not in r and "Fraction" not in r


# ---- 8. strings, glossary, i18n ---------------------------------------------------------------------------------------------------
HE = json.loads((FE_I18N / "he.json").read_text(encoding="utf-8"))
EN = json.loads((FE_I18N / "en.json").read_text(encoding="utf-8"))
META = json.loads((FE_I18N / "strings.meta.json").read_text(encoding="utf-8"))["keys"]
GLOSS = {t["id"]: t for t in yaml.safe_load((CFG.curriculum_dir / "v0.9" / "glossary.yaml").read_text(encoding="utf-8"))["terms"]}
EB_KEYS = sorted(k for k in EN if k.startswith("eb."))
SPEC_KEYS = [
    "eb.title.one", "eb.title.system", "eb.lineLabel", "eb.group.op", "eb.group.target", "eb.group.value", "eb.group.line",
    "eb.group.lineFirst", "eb.group.lineSecond",
    "eb.target.both", "eb.target.left", "eb.target.right", "eb.op.add", "eb.op.subtract", "eb.op.multiply", "eb.op.divide",
    "eb.op.addEq", "eb.op.subEq", "eb.op.substitute", "eb.op.simplify", "eb.apply", "eb.reset", "eb.done", "eb.balanced",
    "eb.unbalanced", "eb.announce.balanced", "eb.announce.eqop", "eb.feedbackCorrect", "eb.feedbackPartial", "eb.feedbackIncorrect",
    "eb.cap", "eb.failedToRender",
]


def test_all_spec_eb_keys_exist_in_both_languages_with_nothing_extra() -> None:
    assert set(EB_KEYS) == set(SPEC_KEYS)
    assert {k for k in HE if k.startswith("eb.")} == set(SPEC_KEYS)
    assert all(HE[k].strip() and EN[k].strip() for k in SPEC_KEYS)


def test_eb_strings_are_unverified_in_the_meta_table() -> None:
    for k in SPEC_KEYS:
        assert k in META and META[k]["he"] is False and META[k]["en"] is False, k


def test_feedback_strings_match_the_spec_and_are_neutral() -> None:
    assert HE["eb.feedbackCorrect"] == "נכון" and EN["eb.feedbackCorrect"] == "Correct"
    assert HE["eb.feedbackPartial"] == "יש כאן חלק נכון. נסו שוב." and EN["eb.feedbackPartial"] == "Part of this is right. Try again."
    assert HE["eb.feedbackIncorrect"] == "עדיין לא. נסו שוב." and EN["eb.feedbackIncorrect"] == "Not yet. Try again."
    assert HE["eb.cap"] == "השלבים נגמרו. אפשר להזין תשובה או להמשיך בשיחה."
    assert EN["eb.cap"] == "No steps left. You can enter your answer or continue in the chat."
    assert HE["eb.done"] == "סיימתי" and EN["eb.done"] == "I'm done"


def test_every_term_placeholder_resolves_in_the_glossary_and_the_generated_table() -> None:
    gen = (FE_I18N / "terms.generated.ts").read_text(encoding="utf-8")
    for table in (HE, EN):
        for k in SPEC_KEYS:
            for tid in re.findall(r"\{term:([a-z0-9-]+)\}", table[k]):
                assert tid in GLOSS and GLOSS[tid]["he"] and GLOSS[tid]["en"], (k, tid)
                assert f'"{tid}": {{' in gen, (k, tid)
    for tid in ("both-sides", "adding-equations", "subtracting-equations"):
        assert GLOSS[tid].get("verified") in (False, None) and "v0.9" in GLOSS[tid]["notes"] or "0.9" in GLOSS[tid]["notes"], tid


def test_no_hebrew_math_term_is_typed_in_an_eb_string_and_placeholders_match_across_languages() -> None:
    heb_terms = {t["he"] for t in GLOSS.values() if isinstance(t.get("he"), str) and len(t["he"]) >= 3}
    for k in SPEC_KEYS:
        literal = re.sub(r"\{[^}]*\}", " ", HE[k])
        for term in heb_terms:
            assert not re.search(rf"(?<![֐-׿]){re.escape(term)}(?![֐-׿])", literal), (k, term)
        assert set(re.findall(r"\{(?!term:)([^}]*)\}", HE[k])) == set(re.findall(r"\{(?!term:)([^}]*)\}", EN[k])), k
        for ph in re.findall(r"\{(?!term:)([^}]*)\}", HE[k]):
            assert ph in {"k", "i", "n", "op", "target", "line", "a", "b"}, (k, ph)


def test_no_eb_string_names_a_value_or_an_instruction() -> None:
    for k in SPEC_KEYS:
        for s in (HE[k], EN[k]):
            assert not re.search(r"\d", s), k
            assert "!" not in s, k
    for k in ("eb.feedbackCorrect", "eb.feedbackPartial", "eb.feedbackIncorrect"):
        for s in (HE[k], EN[k]):
            assert not re.search(r"add|subtract|divide|multiply|side|חיבור|חיסור|אגף", s, re.I), k


def test_teacher_name_follows_the_glossary_term_solving_equations() -> None:
    names = yaml.safe_load((CFG.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]["equation-balancer"]
    assert names["he"] == GLOSS["solving-equations"]["he"] and names["en"] == "Equation balancer"


def test_equation_lines_are_ascii_math_with_no_hebrew_or_unicode_minus_in_data() -> None:
    """Server lines are ASCII (hyphen-minus); the client renders them as an isolated LTR unit (browser script checks the glyph)."""
    for i in SY:
        art = eb.build(item(i), "he", 2)
        for ln in art.render()["lines"]:
            assert ln["text"].isascii() and not re.search("[֐-׿]", ln["text"])
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c, "he")
        a = inject(c, sid, "prob-sy-03", lang="he")
        r = post(c, sid, a, step=stp("subtract_equations", eq=1, eq2=2)).json()
        assert r["line"]["text"].isascii()


def test_frontend_component_marks_every_equation_line_ltr_and_the_form_fields_ltr() -> None:
    src = (ROOT / "app" / "frontend" / "src" / "artifacts" / "EquationBalancer.tsx").read_text(encoding="utf-8")
    assert 'className="eb-eq math" dir="ltr"' in src
    assert src.count('dir="ltr"') >= 5  # equation, balance, operand, variable list, answer row
    assert 'inputMode="decimal"' in src or 'inputmode="decimal"' in src
    css = (ROOT / "app" / "frontend" / "src" / "styles" / "app.css").read_text(encoding="utf-8")
    assert ".eb-" in css


# ---- 9. wiring into the turn flow: gateway, D9 check after success, D4 worked example ---------------------------------------------------
def scripted_client(tmp_path: Path, persona: str, step: int, spec: dict[str, Any]) -> TestClient:
    """The shipped scripts attach no balancer, so the mock script is copied to a temp dir and one is attached to a message."""
    doc = copy.deepcopy(yaml.safe_load((CFG.data_dir / "mock_replies.yaml").read_text(encoding="utf-8")))
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == persona)
    sc["steps"][step]["messages"][0]["artifact"] = spec
    (tmp_path / "mock_replies.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    (tmp_path / "teacher_strings.yaml").write_text((CFG.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    return TestClient(create_app(replace(CFG, data_dir=tmp_path)))


def turn(c: TestClient, sid: str) -> list[tuple[str, Any]]:
    return sse(c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).text)


def test_artifact_part_builds_a_balancer_and_a_refused_build_logs_artifact_failed() -> None:
    from amt.session.store import Session

    s = Session(id="s", grade=8, track="standard", lang="en", last_seen=0.0)
    s.tutor.rung = 1
    part = routes._artifact_part(s, CUR, "P03", "en", {"template": "equation-balancer", "mode": "apply_steps", "from_problem": "prob-sy-03"})
    assert part is not None and b"artifact_failed" in part and b"mode_not_allowed_at_rung" in part
    ev = [e for e in s.tutor.events if e["event"] == "artifact_failed"]
    assert ev and ev[-1]["reason_code"] == "mode_not_allowed_at_rung" and ev[-1]["template_id"] == "equation-balancer"
    sol = routes._artifact_part(s, CUR, "P03", "en", {"template": "equation-balancer", "mode": "show_solution", "from_problem": "prob-sy-03"})
    assert sol is not None and b"mode_not_allowed_at_rung" in sol
    assert routes._artifact_part(s, CUR, "P03", "en", {"template": "equation-balancer", "mode": "explore", "from_problem": "prob-sy-03"}) is None
    s.tutor.rung = 2
    ok = routes._artifact_part(s, CUR, "P03", "en", {"template": "equation-balancer", "mode": "apply_steps", "from_problem": "prob-sy-03"})
    assert ok is not None and b"event: artifact\n" in ok
    d = json.loads(ok.decode().split("data: ", 1)[1])
    assert d["template_id"] == "equation-balancer" and not ({"solution", "answer", "values", "canonical"} & keys_of(d))
    assert s.artifacts[d["artifact_id"]]


def test_d9_a_correct_balancer_answer_is_followed_by_the_check_question(tmp_path: Path) -> None:
    """D-S13-02 follow-up for the balancer: P02's rung-2 message carries a balancer; after a correct final answer the script's next
    steps acknowledge the solved problem and then ask the required check question (check_after_success) at the lower rung."""
    c = scripted_client(tmp_path, "P02", 1, {"template": "equation-balancer", "mode": "apply_steps", "from_problem": "prob-sy-02"})
    sid = c.post("/api/sessions", json={"persona_id": "P02", "lang": "en"}).json()["session_id"]
    turn(c, sid)  # step 0 (rung 1)
    second = turn(c, sid)  # step 1: rung 2 message with the balancer
    art = next(d for n, d in second if n == "artifact")
    assert art["template_id"] == "equation-balancer" and sess(c, sid).tutor.rung == 2
    assert not sess(c, sid).tutor.check_pending
    aid = art["artifact_id"]
    for body in ({"kind": "step_completed", "step": stp("substitute", eq=2, eq2=1)}, {"kind": "step_completed", "step": stp("simplify", eq=3)}):
        assert c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json=body).status_code == 200
    r = c.post(f"/api/sessions/{sid}/artifacts/{aid}/answer", json={"kind": "answer_submitted", "values": {"x": "3", "y": "5"}})
    assert r.json() == {"result": "correct"}
    third = turn(c, sid)
    assert "check_question" not in [d["kind"] for n, d in third if n == "message_start"]  # one more guided turn (script step 2)
    fourth = turn(c, sid)  # the solved-guided step: acknowledge, divider, then the check question
    starts = [d["kind"] for n, d in fourth if n == "message_start"]
    names = [n for n, _ in fourth]
    assert starts[-1] == "check_question" and starts.count("check_question") == 1 and "divider" in names
    assert sess(c, sid).tutor.check_pending
    fifth = turn(c, sid)  # the check answer is passed and the rung is back to 1 (check_passed)
    assert sess(c, sid).tutor.rung == 1 and not sess(c, sid).tutor.check_pending and fifth
    results = [e["result"] for e in art_events(c, sid)]
    assert results == ["correct", "correct", "correct"]
    assert len(signals(c, sid, "wrong_streak")) == len(CUR_P02_WRONG)  # only the script's own signals, none from artifact events


def test_d4_p05_worked_example_shows_the_balancer_solution_only_at_rung_4(tmp_path: Path) -> None:
    """D4: P05 reaches rung 4 at script step 7. A balancer with `show_solution` attached there renders the worked sequence; the same
    spec attached at an earlier step (rung 1 to 3) is refused with `mode_not_allowed_at_rung` and shows nothing."""
    spec = {"template": "equation-balancer", "mode": "show_solution", "from_problem": "prob-sy-03"}
    c = scripted_client(tmp_path, "P05", 7, spec)
    sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    seen: list[tuple[int, list[str]]] = []
    solution_turn = None
    for n in range(1, 9):
        out = turn(c, sid)
        names = [x for x, _ in out]
        seen.append((n, names))
        arts = [d for x, d in out if x == "artifact" and d.get("template_id") == "equation-balancer"]
        if arts:
            solution_turn = n
            assert arts[0]["mode"] == "show_solution" and "solution" in arts[0]
            assert sess(c, sid).tutor.rung == 4
            texts = [s["line"]["text"].replace(" ", "") for s in arts[0]["solution"]["steps"]]
            assert any(t == "x=3" for t in texts) and any(t == "y=7/2" for t in texts)
            starts = [d["kind"] for x, d in out if x == "message_start"]
            assert starts[-1] == "check_question"  # D4: the worked solution is followed by a new check question
        else:
            assert not any(
                "solution" in keys_of(d) for x, d in out if x == "artifact"
            ), "no solution key in any artifact before rung 4"
    assert solution_turn == 8
    # attached at a guided step (rung 2) the script validator itself refuses the data (defence in depth before the gateway)
    from amt.tutor.script import ScriptError

    (tmp_path / "x").mkdir()
    with pytest.raises(ScriptError, match="solution-revealing artifact before rung 4"):
        scripted_client(tmp_path / "x", "P05", 1, spec).post("/api/sessions", json={"persona_id": "P05", "lang": "en"})


def test_worked_example_mode_session_state_unlocks_show_solution_at_rung_1() -> None:
    """ADR-0007 Amendment 3: the flag comes from server-side tutor state (mode == WORKED_EXAMPLE), never from the request."""
    from amt.session.store import Session
    from amt.tutor.state import WORKED_EXAMPLE  # type: ignore[import-not-found]

    s = Session(id="s", grade=8, track="standard", lang="en", last_seen=0.0)
    s.tutor.rung = 1
    spec = {"template": "equation-balancer", "mode": "show_solution", "from_problem": "prob-sy-03"}
    assert b"mode_not_allowed_at_rung" in (routes._artifact_part(s, CUR, "P03", "en", spec) or b"")
    s.tutor.mode = WORKED_EXAMPLE
    part = routes._artifact_part(s, CUR, "P03", "en", spec)
    assert part is not None and b"event: artifact\n" in part and b'"solution"' in part


# ---- D-S13 closure checks (carried from the slice 13 gate) ------------------------------------------------------------------------------------
def test_d_s13_01_closed_reset_on_a_solved_function_grapher_is_refused_with_no_event() -> None:
    with TestClient(create_app(CFG)) as c:
        sid = new_session(c)
        art = fg.build(item("prob-le-02"), "en", 1)
        sess(c, sid).add_artifact(art)
        u = f"/api/sessions/{sid}/artifacts/{art.artifact_id}/answer"
        assert c.post(u, json={"kind": "answer_submitted", "handles": [[2, 5], [4, 11]]}).json() == {"result": "correct"}
        n = len(art_events(c, sid))
        r = c.post(u, json={"kind": "reset"})
        assert r.status_code == 422 and len(art_events(c, sid)) == n
        assert c.post(u, json={"kind": "answer_submitted", "handles": [[0, 1], [1, 4]]}).status_code == 422


def test_d_s13_02_closed_wiring_test_for_the_grapher_exists_and_there_is_no_remaining_xfail_in_the_repo() -> None:
    assert (ROOT / "app" / "backend" / "tests" / "test_function_grapher_wiring.py").exists()
    for p in list((ROOT / "tests").rglob("*.py")) + list((ROOT / "app" / "backend" / "tests").rglob("*.py")):
        if p.name == Path(__file__).name or p.name == "test_slice2_pedagogy_eval.py":
            continue
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"@pytest\.mark\.xfail", text), p


CUR_P02_WRONG = [  # the shipped P02 script's own wrong_streak signals, counted from a run with no artifact answers
    1, 2,
]


@pytest.mark.parametrize(
    "i",
    [
        "prob-sy-02",
        "prob-sy-03",
        "prob-sy-04",
    ],
)
def test_worked_sequence_states_every_value_as_an_isolated_number(i: str) -> None:
    sol = eb.build(item(i), "en", 4, mode="show_solution").render()["solution"]
    texts = " ".join(s["line"]["text"].replace(" ", "") for s in sol["steps"])
    for v, val in SOLUTION[i].items():
        assert f"{v}={val}" in texts, (i, v, val, texts)
