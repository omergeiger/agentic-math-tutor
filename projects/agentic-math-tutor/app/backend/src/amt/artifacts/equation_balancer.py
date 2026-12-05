"""equation-balancer, server side (docs/artifacts/equation-balancer.md "Slice 14 spec", ADR-0007).

Modes: `apply_steps` (the student applies one balanced operation per step; the server computes every result) and
`show_solution` (rung 4 or worked-example mode: a deterministic worked sequence in the same vocabulary).

The server is the source of truth: the record keeps the original equations and the ordered list of APPLIED steps; the lines
are recomputed from those by `replay` (a pure function), so a client cannot move the state. The client payload carries the
given equations and the operation palette only: never the solution values (a leak guard checks it). Operands and typed values
are compared and dropped; the stored event holds IDs, enums and counts only.
"""

from __future__ import annotations

import json
import re
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from typing import Any

from sympy import Poly, Rational, Symbol, zoo
from sympy.core.expr import Expr
from sympy.parsing.sympy_parser import implicit_multiplication, parse_expr, standard_transformations

from amt.artifacts.function_grapher import canonical_strings, payload_keys
from amt.artifacts.registry import ArtifactError, check_mode_for_rung, validate_params
from amt.tutor.events import Event, make_event

TEMPLATE_ID = "equation-balancer"
SCHEMA_VERSION = "0.1"
SUPPORTED_MODES = frozenset({"apply_steps", "show_solution"})
MAX_EVENTS_PER_ARTIFACT = 60
MAX_WORKED_STEPS = 12
COEFF_LIMIT = 99
FORBIDDEN_KEYS = frozenset({"solution", "answer", "values", "canonical"})
ONE_SIDED_MC = "MC-operate-one-side-only"  # attached only when the catalog links it to the item's skill

SINGLE_OPS = ("add", "subtract", "multiply", "divide")
TWO_LINE_OPS = ("add_equations", "subtract_equations", "substitute")
OPS = (*SINGLE_OPS, *TWO_LINE_OPS, "simplify")
TARGETS = ("both", "left", "right")
_NUMBER = re.compile(r"^(-?)(\d{1,2})(?:/(\d{1,2}))?$")
_VAR_TERM = re.compile(r"^(?:(\d{1,2})(?:/(\d{1,2}))?)?([a-z])$")
_TRANSFORMS = (*standard_transformations, implicit_multiplication)


class StepInvalid(ValueError):
    """A malformed or forbidden step or answer: HTTP 422 `step_invalid`, no stored event (it is not an attempt)."""


# ---- parsing and exact linear forms ------------------------------------------------------------------------------------------
def _parse_side(text: str, syms: Mapping[str, Symbol]) -> Expr:
    if "**" in text or re.search(r"[a-z]{2,}", text):
        raise ArtifactError(
            "params_invalid"
        )  # powers and multi-letter names are out of scope (never evaluated)
    try:
        expr = parse_expr(text, local_dict=dict(syms), transformations=_TRANSFORMS)
    except Exception:  # noqa: BLE001 - any parser failure is a refused param, never echoed
        raise ArtifactError("params_invalid") from None
    if (
        not isinstance(expr, Expr)
        or expr.has(zoo)
        or any(not (a.is_Symbol or a.is_Rational) for a in expr.atoms())
    ):
        raise ArtifactError("params_invalid")
    return expr


def _parse_equation(text: str, syms: Mapping[str, Symbol]) -> tuple[Expr, Expr]:
    if text.count("=") != 1:
        raise ArtifactError("params_invalid")
    left, right = (part.strip() for part in text.split("="))
    if not left or not right:
        raise ArtifactError("params_invalid")
    return _parse_side(left, syms), _parse_side(right, syms)


def _linear(expr: Expr, vs: Sequence[Symbol]) -> tuple[tuple[Rational, ...], Rational]:
    """(coefficient per variable, constant) of a first-degree expression; anything else is `params_invalid`."""
    if expr.free_symbols - set(vs):
        raise ArtifactError("params_invalid")
    try:
        poly = Poly(expr, *vs)
    except Exception:  # noqa: BLE001 - a variable in a denominator or a non-polynomial form
        raise ArtifactError("params_invalid") from None
    if not poly.is_zero and poly.total_degree() > 1:
        raise ArtifactError("params_invalid")
    return tuple(poly.coeff_monomial(v) for v in vs), poly.coeff_monomial(1)


def _num(r: Rational) -> str:
    return str(r.p) if r.q == 1 else f"{r.p}/{r.q}"


def _fmt_side(expr: Expr, vs: Sequence[Symbol]) -> str:
    """A side collected: variables in declared order, then the constant. `x`, `-x`, `2x`, `(3/2)x`, `x + 3/2`."""
    coeffs, const = _linear(expr, vs)
    terms: list[tuple[bool, str]] = []
    for c, v in zip(coeffs, vs, strict=True):
        if c == 0:
            continue
        a = abs(c)
        body = str(v) if a == 1 else (f"{a.p}{v}" if a.q == 1 else f"({a.p}/{a.q}){v}")
        terms.append((c < 0, body))
    if const != 0:
        terms.append((const < 0, _num(abs(const))))
    if not terms:
        return "0"
    out = ("-" if terms[0][0] else "") + terms[0][1]
    for neg, body in terms[1:]:
        out += f" {'-' if neg else '+'} {body}"
    return out


def _terms(expr: Expr, vs: Sequence[Symbol]) -> int:
    coeffs, const = _linear(expr, vs)
    return sum(1 for c in coeffs if c != 0) + (1 if const != 0 else 0)


@dataclass(frozen=True)
class Line:
    n: int  # 1-based label: (1), (2) are the given equations, (3) onward the derived ones
    text: str
    lhs: Expr = field(repr=False, compare=False)
    rhs: Expr = field(repr=False, compare=False)


def _line(n: int, text: str, syms: Mapping[str, Symbol]) -> Line:
    lhs, rhs = _parse_equation(text, syms)
    return Line(n, text, lhs, rhs)


@dataclass(frozen=True)
class Step:
    op: str
    operand: str | None
    target: str | None
    eq: int
    eq2: int | None


@dataclass(frozen=True)
class Problem:
    method: str
    texts: tuple[str, ...]
    variables: tuple[str, ...]
    max_steps: int
    allow_one_sided: bool
    syms: Mapping[str, Symbol] = field(repr=False)
    solution: Mapping[str, Fraction] = field(repr=False)  # server-only key material

    @property
    def vs(self) -> list[Symbol]:
        return [self.syms[v] for v in self.variables]

    def given(self) -> list[Line]:
        return [_line(i, t, self.syms) for i, t in enumerate(self.texts, 1)]


def _solve(lines: Sequence[Line], vs: Sequence[Symbol]) -> dict[str, Fraction]:
    """The unique solution of the given equations, exactly; no unique solution is `params_invalid`."""
    rows: list[list[Fraction]] = []
    for ln in lines:
        coeffs, const = _linear(ln.lhs - ln.rhs, vs)
        rows.append([Fraction(int(c.p), int(c.q)) for c in coeffs] + [Fraction(-int(const.p), int(const.q))])
    n = len(vs)
    for col in range(n):  # Gauss-Jordan elimination over Fractions
        piv = next((r for r in range(col, n) if rows[r][col] != 0), None)
        if piv is None:
            raise ArtifactError("params_invalid")
        rows[col], rows[piv] = rows[piv], rows[col]
        rows[col] = [v / rows[col][col] for v in rows[col]]
        for r in range(n):
            if r != col and rows[r][col] != 0:
                f = rows[r][col]
                rows[r] = [a - f * b for a, b in zip(rows[r], rows[col], strict=True)]
    return {str(v): rows[i][n] for i, v in enumerate(vs)}


def _solved_form(ln: Line, variables: Sequence[str]) -> str | None:
    """`v` when the line reads `v = expression` with v declared and absent from the expression."""
    if ln.lhs.is_Symbol and str(ln.lhs) in variables and ln.lhs not in ln.rhs.free_symbols:
        return str(ln.lhs)
    return None


def resolve_params(item: Mapping[str, Any], mode: str | None = None) -> dict[str, Any]:
    """Params of `item['artifact']` (the bank item is the only source), schema-validated. The bank form omits `mode`."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    raw = dict(art.get("params") or {})
    raw["mode"] = mode if mode is not None else raw.get("mode", "apply_steps")
    return validate_params(TEMPLATE_ID, {"schema_version": SCHEMA_VERSION, **raw})


def resolve_problem(params: Mapping[str, Any]) -> Problem:
    """Section 2 of the spec: linear, unique solution, declared variables, method rules. Any failure is `params_invalid`."""
    texts = tuple(str(t) for t in params["equations"])
    method = str(params["method"])
    letters = sorted({c for t in texts for c in t if "a" <= c <= "z"})
    declared = tuple(params["variables"]) if "variables" in params else tuple(letters)
    if (
        len(set(declared)) != len(declared)
        or not set(letters) <= set(declared)
        or not 1 <= len(declared) <= 2
    ):
        raise ArtifactError("params_invalid")
    if len(texts) != len(declared) or (method == "one_variable") != (len(texts) == 1):
        raise ArtifactError("params_invalid")  # one equation per unknown: unique solution only
    syms = {v: Symbol(v) for v in declared}
    problem = Problem(
        method,
        texts,
        declared,
        int(params.get("max_steps", 8)),
        bool(params.get("allow_one_sided", True)),
        syms,
        {},
    )
    lines = problem.given()
    for ln in lines:
        coeffs, _ = _linear(ln.lhs - ln.rhs, problem.vs)
        if all(c == 0 for c in coeffs):
            raise ArtifactError("params_invalid")  # 0 = 0 and 0 = 5 have no unique solution
        atoms = [a for a in (*ln.lhs.atoms(Rational), *ln.rhs.atoms(Rational)) if a.is_Rational]
        if any(abs(a.p) > COEFF_LIMIT or a.q > COEFF_LIMIT for a in atoms):
            raise ArtifactError("params_invalid")
    solution = _solve(lines, problem.vs)
    if method == "substitution" and not any(_solved_form(ln, declared) for ln in lines):
        raise ArtifactError("params_invalid")
    return Problem(method, texts, declared, problem.max_steps, problem.allow_one_sided, syms, solution)


# ---- step validation and the step engine -------------------------------------------------------------------------------------
def _operand(text: str, op: str, p: Problem) -> Expr:
    """The operand as an exact expression: a number, or (add and subtract only) a declared variable term."""
    if (m := _VAR_TERM.match(text)) is not None:
        if op not in ("add", "subtract") or m.group(3) not in p.variables:
            raise StepInvalid("operand")
        num, den = int(m.group(1) or 1), int(m.group(2) or 1)
        if num == 0 or den == 0:
            raise StepInvalid("operand")
        return Rational(num, den) * p.syms[m.group(3)]
    m = _NUMBER.match(text)
    if m is None:
        raise StepInvalid("operand")
    num, den = int(m.group(2)), int(m.group(3) or 1)
    if den == 0 or (m.group(1) and op in ("add", "subtract")):
        raise StepInvalid("operand")  # add and subtract take a non-negative operand
    if op in ("multiply", "divide") and num == 0:
        raise StepInvalid("operand")  # never multiply or divide by zero
    return Rational(num, den) * (-1 if m.group(1) else 1)


def _holds(line: Line, p: Problem) -> bool:
    sub = {p.syms[v]: Rational(f.numerator, f.denominator) for v, f in p.solution.items()}
    return bool((line.lhs - line.rhs).subs(sub) == 0)


def _proportional(a: Line, b: Line, vs: Sequence[Symbol]) -> bool:
    """Same solution set: the two linear forms differ by a non-zero factor."""
    ca, ka = _linear(a.lhs - a.rhs, vs)
    cb, kb = _linear(b.lhs - b.rhs, vs)
    va, vb = [*ca, ka], [*cb, kb]
    i = next((k for k, v in enumerate(va) if v != 0), None)
    if i is None or vb[i] == 0:
        return False
    f = vb[i] / va[i]
    return all(y == f * x for x, y in zip(va, vb, strict=True))


def _bracket(expr_text: str, before: str) -> str:
    """The replacement for a variable in a substitution: brackets unless it is a plain non-negative integer that does not
    touch a coefficient."""
    if re.fullmatch(r"\d+", expr_text) and not (before and (before[-1].isalnum() or before[-1] == ")")):
        return expr_text
    return f"({expr_text})"


def _substituted_text(src: Line, solved: Line, v: str) -> str:
    rhs_text = solved.text.split("=", 1)[1].strip()
    out: list[str] = []
    done = 0
    for m in re.finditer(rf"(?<![a-z]){v}(?![a-z])", src.text):
        out.append(src.text[done : m.start()])
        out.append(_bracket(rhs_text, "".join(out)))
        done = m.end()
    out.append(src.text[done:])
    return "".join(out)


def _need(lines: Sequence[Line], n: int | None) -> Line:
    if n is None or not 1 <= n <= len(lines):
        raise StepInvalid("line")
    return lines[n - 1]


def derive(lines: Sequence[Line], step: Step, p: Problem) -> Line:
    """The new line a step produces (not judged). Raises `StepInvalid` for a malformed or forbidden step."""
    if step.op not in OPS or len(lines) >= len(p.texts) + p.max_steps:
        raise StepInvalid("op")
    vs = p.vs
    src = _need(lines, step.eq)
    n = len(lines) + 1
    if step.op in SINGLE_OPS:
        if step.eq2 is not None or step.target not in TARGETS or step.operand is None:
            raise StepInvalid("shape")
        if step.target != "both" and not p.allow_one_sided:
            raise StepInvalid("target")
        opnd = _operand(step.operand, step.op, p)
        left, right = src.lhs, src.rhs
        if step.op in ("add", "subtract"):
            delta = opnd if step.op == "add" else -opnd
            left = left + delta if step.target in ("both", "left") else left
            right = right + delta if step.target in ("both", "right") else right
        else:
            factor = opnd if step.op == "multiply" else 1 / opnd
            left = left * factor if step.target in ("both", "left") else left
            right = right * factor if step.target in ("both", "right") else right
        return _line(n, f"{_fmt_side(left, vs)} = {_fmt_side(right, vs)}", p.syms)
    if step.operand is not None or step.target not in (None, "both"):
        raise StepInvalid("shape")
    if step.op == "simplify":
        if step.eq2 is not None:
            raise StepInvalid("shape")
        return _line(n, f"{_fmt_side(src.lhs, vs)} = {_fmt_side(src.rhs, vs)}", p.syms)
    other = _need(lines, step.eq2)
    if other.n == src.n or len(p.texts) != 2:
        raise StepInvalid("line")
    if step.op == "substitute":
        v = _solved_form(other, p.variables)
        if v is None or p.syms[v] not in src.lhs.free_symbols | src.rhs.free_symbols:
            raise StepInvalid("substitute")
        return _line(n, _substituted_text(src, other, v), p.syms)
    sign = 1 if step.op == "add_equations" else -1
    left, right = src.lhs + sign * other.lhs, src.rhs + sign * other.rhs
    return _line(n, f"{_fmt_side(left, vs)} = {_fmt_side(right, vs)}", p.syms)


def _variables_in(line: Line, vs: Sequence[Symbol]) -> int:
    coeffs, _ = _linear(line.lhs - line.rhs, vs)
    return sum(1 for c in coeffs if c != 0)


def _side_terms(line: Line, vs: Sequence[Symbol]) -> int:
    return _terms(line.lhs, vs) + _terms(line.rhs, vs)


def _isolated(line: Line) -> bool:
    return bool(line.lhs.is_Symbol and line.rhs.is_Rational)


def judge(lines: Sequence[Line], new: Line, step: Step, p: Problem) -> str:
    """Section 4 of the spec: equivalence first (`incorrect`, not applied), then the progress measure, else `partial`."""
    vs = p.vs
    src = lines[step.eq - 1]
    if step.op in SINGLE_OPS or step.op == "simplify":
        if not _proportional(src, new, vs):
            return "incorrect"
    elif not _holds(new, p):
        return "incorrect"
    sources = [src] if step.eq2 is None else [src, lines[step.eq2 - 1]]
    if _isolated(new) and _variables_in(new, vs) == 1:
        return "correct"
    if _variables_in(new, vs) < min(_variables_in(s, vs) for s in sources):
        return "correct"
    if step.eq2 is None and step.op != "simplify" and _side_terms(new, vs) < _side_terms(src, vs):
        return "correct"
    if step.op in ("multiply", "divide") and len(p.texts) == 2 and _aligns(lines, src, new, vs):
        return "correct"
    if step.op == "simplify" and new.text.replace(" ", "") != src.text.replace(" ", ""):
        return "correct"
    if step.op == "substitute" and _variables_in(new, vs) == 1:
        return "correct"
    return "partial"


def _aligns(lines: Sequence[Line], src: Line, new: Line, vs: Sequence[Symbol]) -> bool:
    """Elimination preparation (d): scaling makes the absolute coefficient of some variable equal to that variable's in the
    other given line, where it was not equal before."""
    others = [g for g in lines[:2] if g.n != src.n]
    cn, _ = _linear(new.lhs - new.rhs, vs)
    cs, _ = _linear(src.lhs - src.rhs, vs)
    for g in others:
        cg, _ = _linear(g.lhs - g.rhs, vs)
        if any(n != 0 and abs(n) == abs(c) and abs(s) != abs(c) for n, s, c in zip(cn, cs, cg, strict=True)):
            return True
    return False


def replay(p: Problem, steps: Sequence[Step]) -> list[Line]:
    """The lines after the applied steps: a pure function of the original equations and the step list."""
    lines = p.given()
    for s in steps:
        lines.append(derive(lines, s, p))
    return lines


# ---- the worked sequence (show_solution) -------------------------------------------------------------------------------------
def _var_term(c: Rational, v: Symbol) -> str:
    a = abs(c)
    if a.q == 1:
        return f"{'' if a.p == 1 else a.p}{v}"
    return f"{a.p}/{a.q}{v}"


def _isolate(p: Problem, lines: list[Line], steps: list[Step], k: int) -> int:
    """Append steps that turn line `k` into `v = number`; returns the label of the final line."""
    vs = p.vs
    for _ in range(6):
        ln = lines[k - 1]
        collected = f"{_fmt_side(ln.lhs, vs)} = {_fmt_side(ln.rhs, vs)}"
        if ln.text.replace(" ", "") != collected.replace(" ", ""):
            step: Step | None = Step(
                "simplify", None, None, k, None
            )  # also for `y = 2(3) - 1`: state `y = 5`
        elif _isolated(ln):
            return k
        else:
            step = _next_isolating_step(ln, k, vs)
        if step is None:
            return k
        steps.append(step)
        lines.append(derive(lines, step, p))
        k = len(lines)
    return k


def _next_isolating_step(ln: Line, k: int, vs: Sequence[Symbol]) -> Step | None:
    cl, kl = _linear(ln.lhs, vs)
    cr, _ = _linear(ln.rhs, vs)
    for c, v in zip(cr, vs, strict=True):  # variable terms to the left
        if c != 0:
            return Step("subtract" if c > 0 else "add", _var_term(c, v), "both", k, None)
    if kl != 0:  # constants to the right
        return Step("subtract" if kl > 0 else "add", _num(abs(kl)), "both", k, None)
    coef = next((c for c in cl if c != 0), None)
    if coef is not None and coef != 1:
        return Step("divide", _num(coef), "both", k, None)
    return None


def _scaling(p: Problem, lines: Sequence[Line]) -> tuple[Step, Step | None]:
    """Elimination: the combining step and the optional scaling step before it. Combines (1) and (2) directly when the
    absolute coefficients of a variable already match; otherwise scales one given line so that they do."""
    vs = p.vs
    (c1, _), (c2, _) = (_linear(ln.lhs - ln.rhs, vs) for ln in lines[:2])
    for i in range(len(vs)):
        if c1[i] != 0 and abs(c1[i]) == abs(c2[i]):
            return Step("add_equations" if c1[i] == -c2[i] else "subtract_equations", None, None, 1, 2), None
    options: list[tuple[int, int, int, Step, Step]] = []
    for i in range(len(vs)):
        for src, dst, cs, cd in ((1, 2, c1[i], c2[i]), (2, 1, c2[i], c1[i])):
            if cs == 0 or cd == 0:
                continue
            f = abs(cd) / abs(cs)  # scale the source line so that |cs| becomes |cd|
            if f.p <= COEFF_LIMIT and f.q <= COEFF_LIMIT and f != 1:
                op = "add_equations" if cs * f == -cd else "subtract_equations"
                combine = Step(op, None, None, 3, dst) if src == 1 else Step(op, None, None, dst, 3)
                options.append((f.q, f.p, i, combine, Step("multiply", _num(f), "both", src, None)))
    if options:  # the plainest multiplier first: whole numbers, then the smallest
        best = min(options, key=lambda o: o[:3])
        return best[3], best[4]
    raise ArtifactError("params_invalid")


def worked_steps(p: Problem) -> list[Step]:
    """A deterministic worked sequence, every step in the palette vocabulary and `correct` under `judge`."""
    p = replace(
        p, max_steps=MAX_WORKED_STEPS
    )  # the cap of the student's own steps does not bound the worked example
    lines = p.given()
    steps: list[Step] = []

    def add(s: Step) -> None:
        steps.append(s)
        lines.append(derive(lines, s, p))

    if p.method == "one_variable":
        _isolate(p, lines, steps, 1)
        return steps
    if p.method == "elimination":
        combine, scale = _scaling(p, lines)
        if scale is not None:
            add(scale)
        add(combine)
    else:  # substitution: the solved-form line goes into the other equation
        solved = next(ln for ln in lines if _solved_form(ln, p.variables))
        add(Step("substitute", None, None, 2 if solved.n == 1 else 1, solved.n))
    done = lines[_isolate(p, lines, steps, len(lines)) - 1]
    if not _isolated(done):
        return steps
    v = done.lhs
    holders = [
        ln
        for ln in lines[:2]
        if v in ln.lhs.free_symbols | ln.rhs.free_symbols and _variables_in(ln, p.vs) > 1
    ]
    if (
        holders
    ):  # back-substitute into the solved-form line when there is one, else the first line that holds both
        target = next((ln for ln in holders if _solved_form(ln, p.variables)), holders[0])
        add(Step("substitute", None, None, target.n, done.n))
        _isolate(p, lines, steps, len(lines))
    return steps


# ---- leak guard and the render payload ---------------------------------------------------------------------------------------
def build_render(p: Problem, lines: Sequence[Line]) -> dict[str, Any]:
    ops = [*SINGLE_OPS]
    if len(p.texts) == 2:
        ops += ["add_equations", "subtract_equations"] if p.method == "elimination" else ["substitute"]
    ops.append("simplify")
    return {
        "method": p.method,
        "variables": list(p.variables),
        "max_steps": p.max_steps,
        "allow_one_sided": p.allow_one_sided,
        "ops": ops,
        "lines": [{"n": ln.n, "text": ln.text} for ln in lines],
    }


def leak_guard(item: Mapping[str, Any], payload: Mapping[str, Any]) -> None:
    """Before rung 4: the serialized payload holds no forbidden key and none of the item's canonical answer strings."""
    if FORBIDDEN_KEYS & set(payload_keys(payload)):
        raise ArtifactError("answer_leak_guard")
    flat = re.sub(r"\s+", "", json.dumps(payload, ensure_ascii=False))
    if any(re.sub(r"\s+", "", c) in flat for c in canonical_strings(item.get("answer")) if c.strip()):
        raise ArtifactError("answer_leak_guard")


def _fraction(text: str) -> Fraction:
    if not re.fullmatch(r"-?\d{1,4}(/\d{1,4})?", text):
        raise StepInvalid("value")
    try:
        return Fraction(text)
    except ZeroDivisionError:
        raise StepInvalid("value") from None


# ---- the session record ------------------------------------------------------------------------------------------------------
@dataclass
class EquationBalancerArtifact:
    artifact_id: str
    mode: str
    lang: str
    # Server-only: the problem holds the solution, the steps hold the applied operations (repr=False, D-S10-05).
    problem: Problem = field(repr=False)
    payload: dict[str, Any] = field(repr=False)
    steps: list[Step] = field(default_factory=list, repr=False)
    swapped_mc: list[tuple[tuple[Fraction, ...], str]] = field(default_factory=list, repr=False)
    one_sided_mc: str | None = field(default=None, repr=False)
    attempts: int = 0
    locked: bool = False  # no more steps and no Reset: the step cap was reached or the answer was correct
    solved: bool = False  # a correct answer: everything is refused (D-S13-01)
    events: int = 0

    def render(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "template_id": TEMPLATE_ID,
            "schema_version": SCHEMA_VERSION,
            "mode": self.mode,
            **self.payload,
        }

    @property
    def over_cap(self) -> bool:
        """At most 60 events per artifact; the rest are ignored with `{"result": "none"}` (no error)."""
        return self.events >= MAX_EVENTS_PER_ARTIFACT

    def lines(self) -> list[Line]:
        """The server's state, recomputed from the original equations and the applied steps."""
        return replay(self.problem, self.steps)

    def _event(
        self,
        kind: str,
        result: str,
        mc_id: str | None,
        allow: Mapping[str, frozenset[str]],
        step_index: int | None = None,
    ) -> Event:
        self.events += 1
        fields = {
            "template_id": TEMPLATE_ID,
            "kind": kind,
            "result": result,
            "attempt_n": self.attempts,
            "step_index": step_index,
            "mc_id": mc_id,  # a catalog id from the curriculum, never a value
        }
        return make_event(allow, "artifact_event", fields)

    def _acts(self, *, answering: bool = False) -> None:
        """After the step cap only the answer row stays open (spec section 11, D-S14-04); a correct answer locks everything."""
        if self.mode != "apply_steps" or self.solved or (self.locked and not answering):
            raise ArtifactError("params_invalid")

    def interaction(self, allow: Mapping[str, frozenset[str]]) -> Event:
        self._acts()
        return self._event("interaction", "none", None, allow)

    def reset(self, allow: Mapping[str, frozenset[str]]) -> Event:
        """Restores the original equations and clears the step list. A solved or capped artifact cannot be reset (a reset
        would grant a fresh cap)."""
        self._acts()
        self.steps.clear()
        return self._event("reset", "none", None, allow)

    def step(
        self, allow: Mapping[str, frozenset[str]], *, step: Step
    ) -> tuple[str, bool, Line | None, Event]:
        """One committed step. Returns (result, applied, new line, event). A malformed step raises `StepInvalid` (no event)."""
        self._acts()
        p = self.problem
        lines = self.lines()
        new = derive(lines, step, p)  # StepInvalid for a forbidden or malformed step
        result = judge(lines, new, step, p)
        index = len(self.steps)
        applied = result != "incorrect"
        mc_id: str | None = None
        if applied:
            self.steps.append(step)
            self.locked = len(self.steps) >= p.max_steps
        else:
            mc_id = self.one_sided_mc if step.target in ("left", "right") else None
        return (
            result,
            applied,
            (new if applied else None),
            self._event("step_completed", result, mc_id, allow, index),
        )

    def submit(self, allow: Mapping[str, frozenset[str]], *, values: Mapping[str, str]) -> tuple[str, Event]:
        """The final answer row, checked against the server-held solution of the given equations (never the bank string).
        Still accepted after the step cap."""
        self._acts(answering=True)
        p = self.problem
        if not values or not set(values) <= set(p.variables):
            raise StepInvalid("values")
        given = {v: _fraction(str(raw)) for v, raw in values.items()}
        right = sum(1 for v, f in given.items() if p.solution[v] == f)
        total = len(p.variables)
        result = "correct" if right == total else ("partial" if right else "incorrect")
        mc_id: str | None = None
        if result == "incorrect" and set(given) == set(p.variables):
            sent = tuple(given[v] for v in p.variables)
            true = tuple(p.solution[v] for v in p.variables)
            if len(sent) == 2 and sent == (true[1], true[0]) and true[0] != true[1]:
                mc_id = next((mc for pair, mc in self.swapped_mc if pair == sent), None)
        self.attempts += 1
        if result == "correct":
            self.solved = self.locked = True
        return result, self._event("answer_submitted", result, mc_id, allow)


def _pair_values(wrong: Any) -> tuple[Fraction, ...] | None:
    """The ordered values of a common-error wrong answer: `(5, 3)` or `{notebook: 4, pen: 6}`, else None."""
    try:
        if isinstance(wrong, str):
            m = re.fullmatch(r"\s*\(\s*(-?[\d/]+)\s*,\s*(-?[\d/]+)\s*\)\s*", wrong.replace("−", "-"))
            return None if m is None else (Fraction(m.group(1)), Fraction(m.group(2)))
        if isinstance(wrong, Mapping) and len(wrong) == 2:
            return tuple(Fraction(str(v)) for v in wrong.values())
    except (ValueError, ZeroDivisionError):
        return None
    return None


def solution_render(p: Problem) -> dict[str, Any]:
    """The worked sequence for rung 4 or worked-example mode (the only auto-solving mode)."""
    steps = worked_steps(p)
    lines = replay(replace(p, max_steps=MAX_WORKED_STEPS), steps)
    given = len(p.texts)
    return {
        "variables": list(p.variables),
        "method": p.method,
        "lines": [{"n": ln.n, "text": ln.text} for ln in lines[:given]],
        "steps": [
            {
                "i": i,
                "op": s.op,
                "operand": s.operand,
                "target": s.target,
                "eq": s.eq,
                "eq2": s.eq2,
                "line": {"n": lines[given - 1 + i].n, "text": lines[given - 1 + i].text},
            }
            for i, s in enumerate(steps, 1)
        ],
    }


def build(
    item: Mapping[str, Any],
    lang: str,
    rung: int,
    *,
    mode: str | None = None,
    worked_example: bool = False,
    one_sided_mc: str | None = None,
) -> EquationBalancerArtifact:
    """Gateway step: rung check, params validation, constraints, payload, leak guard, record. `worked_example` is set only by
    the Orchestrator from server-side session state (ADR-0007 Amendment 3). `one_sided_mc` is passed by the caller only when
    the catalog links `ONE_SIDED_MC` to the item's skill."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    chosen = mode if mode is not None else (art.get("params") or {}).get("mode", "apply_steps")
    if not isinstance(chosen, str) or chosen not in SUPPORTED_MODES:
        raise ArtifactError("params_invalid")
    check_mode_for_rung(TEMPLATE_ID, chosen, rung, worked_example=worked_example)
    problem = resolve_problem(resolve_params(item, chosen))
    if chosen == "show_solution":
        payload: dict[str, Any] = {"solution": solution_render(problem)}
    else:
        payload = build_render(problem, problem.given())
    rec = EquationBalancerArtifact(
        f"a_{secrets.token_hex(4)}", chosen, lang, problem=problem, payload=payload, one_sided_mc=one_sided_mc
    )
    if chosen != "show_solution":
        leak_guard(item, rec.render())
    for e in item.get("common_errors") or []:
        values = _pair_values(e.get("wrong_answer"))
        if values is not None and e.get("mc_id"):
            rec.swapped_mc.append((values, str(e["mc_id"])))
    return rec
