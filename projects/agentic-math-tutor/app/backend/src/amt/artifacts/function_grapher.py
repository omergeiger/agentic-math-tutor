"""function-grapher, server side (docs/artifacts/function-grapher.md "Slice 13 spec", ADR-0007).

Modes built here: `build_line`, `fit_line`, `find_intersection` (the student places handles or a marker, one committed answer
is graded), `read_slope_intercept`, `model_situation`, `investigate` (the student moves a marker; the answer is typed in the
chat) and `show_solution` (rung 4 or worked-example mode). `explore` validates against the schema but is not built
(`SUPPORTED_MODES`).

All geometry is exact: every number is a `fractions.Fraction` (a lattice value is a multiple of 0.5 times an integer step).
`FunctionGrapherArtifact` is the session-scoped, in-memory record. The client payload carries geometry only: no `m`, `b`,
equation, intercept or intersection before rung 4 (a leak guard checks it). The student's handle or marker coordinates are
compared and dropped; the stored event holds IDs, enums and counts only.
"""

from __future__ import annotations

import json
import math
import re
import secrets
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from amt.artifacts.registry import ArtifactError, check_mode_for_rung, validate_params
from amt.tutor.events import Event, make_event

TEMPLATE_ID = "function-grapher"
SCHEMA_VERSION = "0.1"
SUPPORTED_MODES = frozenset(
    {
        "build_line",
        "fit_line",
        "find_intersection",
        "read_slope_intercept",
        "model_situation",
        "investigate",
        "show_solution",
    }
)
HANDLE_MODES = frozenset({"build_line", "fit_line", "find_intersection"})
LINE_MODES = frozenset({"read_slope_intercept", "model_situation", "investigate"})
MAX_EVENTS_PER_ARTIFACT = 60
RANGE_LIMIT = 50
FORBIDDEN_KEYS = frozenset({"m", "b", "slope", "intercept", "equation", "solution", "intersection", "answer"})
MINUS = "\u2212"  # true minus sign
_QUARTER = Fraction(1, 4)
_TEN = Fraction(1, 10)

Pt = tuple[Fraction, Fraction]


@dataclass(frozen=True)
class Line:
    """y = m*x + b, exact."""

    m: Fraction
    b: Fraction


def _fr(v: Any) -> Fraction:
    """Exact value of a JSON or YAML number (its shortest decimal form, so 0.3 is 3/10, not a binary float)."""
    if isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v):
        raise ArtifactError("params_invalid")
    return Fraction(str(v))


def _n(v: Fraction) -> int | float:
    """JSON number for a render field: finite, at most 6 decimals."""
    r = round(float(v), 6)
    return int(r) if r.is_integer() else r


def _pair(p: Pt) -> list[int | float]:
    return [_n(p[0]), _n(p[1])]


# ---- parsers for the item's common-error strings (the linear parser of the answer checker does not exist yet) ------------
_NUM = r"\d+(?:\.\d+)?"
_TERM = re.compile(rf"^([+-]?)({_NUM})?(?:/(\d+))?(\*?x)?(?:/(\d+))?$")
_PAIR_NUM = rf"-?{_NUM}(?:/\d+)?"
_PAIR = re.compile(rf"^\(({_PAIR_NUM}),({_PAIR_NUM})\)$")


def _clean(text: str) -> str:
    return re.sub(r"\s+", "", text.replace(MINUS, "-").lower())


def parse_line(text: str) -> Line | None:
    """`y = 3*x + 4`, `y = x/3 + 13/3`, `y = -x/2 + 9/2` as an exact line; anything else is None (ignored by the matcher)."""
    s = _clean(text)
    if not s.startswith("y="):
        return None
    rhs = s[2:]
    terms = re.findall(r"[+-]?[^+-]+", rhs)
    if not terms or "".join(terms) != rhs:
        return None
    m = b = Fraction(0)
    for term in terms:
        g = _TERM.match(term)
        if g is None:
            return None
        sign, num, den1, x, den2 = g.groups()
        if num is None and x is None:
            return None
        try:
            value = Fraction(num) if num is not None else Fraction(1)
            for den in (den1, den2):
                if den is not None:
                    value /= int(den)
        except ZeroDivisionError:
            return None
        value = -value if sign == "-" else value
        if x:
            m += value
        else:
            b += value
    return Line(m, b)


def parse_pair(text: str) -> Pt | None:
    """`(2, 3)` or `(7/2, 3)` as an exact ordered pair, else None."""
    g = _PAIR.match(_clean(text))
    if g is None:
        return None
    try:
        return Fraction(g.group(1)), Fraction(g.group(2))
    except ZeroDivisionError:
        return None


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for v in value.values():
            yield from _strings(v)


# ---- geometry --------------------------------------------------------------------------------------------------------------
def _through(a: Pt, b: Pt) -> Line | None:
    if a[0] == b[0]:
        return None
    m = (b[1] - a[1]) / (b[0] - a[0])
    return Line(m, a[1] - m * a[0])


def _on(line: Line, p: Pt) -> bool:
    return line.m * p[0] + line.b == p[1]


def _clip(line: Line, xr: Pt, yr: Pt) -> tuple[Fraction, Fraction, Fraction, Fraction] | None:
    """The visible part of the line inside the plot, as two endpoints (left to right), or None when nothing is visible."""
    lo, hi = xr
    if line.m == 0:
        return (lo, line.b, hi, line.b) if yr[0] <= line.b <= yr[1] else None
    xa, xb = sorted(((yr[0] - line.b) / line.m, (yr[1] - line.b) / line.m))
    lo, hi = max(lo, xa), min(hi, xb)
    if lo >= hi:
        return None
    return lo, line.m * lo + line.b, hi, line.m * hi + line.b


def _floor_to(v: Fraction, step: Fraction) -> Fraction:
    return math.floor(v / step) * step


def _ceil_to(v: Fraction, step: Fraction) -> Fraction:
    return math.ceil(v / step) * step


def _round_to(v: Fraction, step: Fraction) -> Fraction:
    return math.floor(v / step + Fraction(1, 2)) * step


def _on_lattice(v: Fraction, snap: Fraction) -> bool:
    return v % snap == 0


@dataclass(frozen=True)
class Geometry:
    """Everything resolved from the validated params; server side only."""

    mode: str
    step: Fraction
    xr: Pt
    yr: Pt
    axis: tuple[str, str]
    points: tuple[Pt, ...]
    labels: tuple[str, ...]
    fixed_slope: Fraction | None
    lines: tuple[Line, ...]  # the lines drawn (given, or derived from points in show_solution)
    target: Line | None  # build_line (two or more points) and fit_line
    intersection: Pt | None


def _derive_target(pts: Sequence[Pt], *, minimum: int, maximum: int) -> Line:
    """The one line through collinear points with distinct x values and a non-zero slope."""
    if not minimum <= len(pts) <= maximum:
        raise ArtifactError("params_invalid")
    first = _through(pts[0], pts[1])
    if first is None or first.m == 0 or any(not _on(first, p) for p in pts):
        raise ArtifactError("params_invalid")
    if len({p[0] for p in pts}) != len(pts):
        raise ArtifactError("params_invalid")
    return first


def _auto_y_range(values: list[Fraction], step: Fraction, floor_at_zero: bool) -> Pt:
    """Spec "Resolved ranges": include 0, widen by max(1, ceil(0.1 * span)), round outward to the grid step."""
    values = [*values, Fraction(0)]
    lo, hi = min(values), max(values)
    margin = max(1, math.ceil(_TEN * (hi - lo)))
    lo_out = lo if (floor_at_zero and lo >= 0) else lo - margin
    return _floor_to(lo_out, step), _ceil_to(hi + margin, step)


def resolve_geometry(params: Mapping[str, Any]) -> Geometry:  # noqa: C901 - one flat list of the spec's constraints
    """Constraints 1 to 6 of the spec (the schema cannot state them). Any failure is `params_invalid`."""
    mode = str(params["mode"])
    if mode not in SUPPORTED_MODES:
        raise ArtifactError("params_invalid")
    step = _fr(params.get("grid_step", 1))
    raw_x = params.get("x_range", [-10, 10])
    xr: Pt = (_fr(raw_x[0]), _fr(raw_x[1]))
    if not xr[0] < xr[1]:
        raise ArtifactError("params_invalid")
    pts: list[Pt] = [(_fr(p[0]), _fr(p[1])) for p in params.get("points", [])]
    labels = tuple(params.get("point_labels", []))
    if len(set(labels)) != len(labels) or len(labels) > len(pts):
        raise ArtifactError("params_invalid")
    lines = [Line(_fr(item["m"]), _fr(item["b"])) for item in params.get("lines", [])]
    if any(ln.m % _QUARTER or ln.b % _QUARTER for ln in lines):
        raise ArtifactError("params_invalid")
    given_lines = list(lines)
    fixed = _fr(params["fixed_slope"]) if "fixed_slope" in params else None
    axis_keys = params.get("axis_label_keys") or {}
    axis = (str(axis_keys.get("x", "x")), str(axis_keys.get("y", "y")))

    target: Line | None = None
    intersection: Pt | None = None
    est_values: list[Fraction] = []
    if mode == "build_line":
        if lines:
            raise ArtifactError("params_invalid")
        if len(pts) == 1:
            if fixed is None:
                raise ArtifactError("params_invalid")
            est_values = [
                pts[0][1],
                pts[0][1] - 2 * fixed,
                pts[0][1] + 2 * fixed,
            ]  # the target at px - 2 and px + 2
        else:
            if fixed is not None:
                raise ArtifactError("params_invalid")
            target = _derive_target(pts, minimum=2, maximum=3)
            est_values = [p[1] for p in pts]
    elif mode == "fit_line":
        if lines or fixed is not None:
            raise ArtifactError("params_invalid")
        target = _derive_target(pts, minimum=3, maximum=6)
        est_values = [p[1] for p in pts]
    elif mode == "find_intersection":
        if pts or fixed is not None or len(lines) != 2 or lines[0].m == lines[1].m:
            raise ArtifactError("params_invalid")
        x = (lines[1].b - lines[0].b) / (lines[0].m - lines[1].m)
        intersection = (x, lines[0].m * x + lines[0].b)
        est_values = [intersection[1]]
    elif mode in LINE_MODES:
        if pts or fixed is not None or len(lines) != 1:
            raise ArtifactError("params_invalid")
        if mode == "model_situation" and axis[0] in ("time", "distance") and xr[0] < 0:
            raise ArtifactError("params_invalid")
    else:  # show_solution
        if not lines and not pts:
            raise ArtifactError("params_invalid")
        if not lines:
            if len(pts) == 1:
                if fixed is None:
                    raise ArtifactError("params_invalid")
                lines = [Line(fixed, pts[0][1] - fixed * pts[0][0])]
            else:
                if fixed is not None:
                    raise ArtifactError("params_invalid")
                lines = [_derive_target(pts, minimum=2, maximum=6)]
            est_values = [p[1] for p in pts]
        if len(lines) == 2 and lines[0].m != lines[1].m:
            x = (lines[1].b - lines[0].b) / (lines[0].m - lines[1].m)
            intersection = (x, lines[0].m * x + lines[0].b)
            est_values.append(intersection[1])
    for ln in given_lines:  # each given line at both ends of x_range
        est_values += [ln.m * xr[0] + ln.b, ln.m * xr[1] + ln.b]

    if "y_range" in params:
        yr: Pt = (_fr(params["y_range"][0]), _fr(params["y_range"][1]))
        if not yr[0] < yr[1]:
            raise ArtifactError("params_invalid")
    else:
        yr = _auto_y_range(est_values, step, axis[1] in ("price", "distance"))
    if max(abs(v) for v in (*xr, *yr)) > RANGE_LIMIT:
        raise ArtifactError("params_invalid")

    inside = all(xr[0] <= p[0] <= xr[1] and yr[0] <= p[1] <= yr[1] for p in pts)
    if not inside:
        raise ArtifactError("params_invalid")
    if mode in ("read_slope_intercept", "investigate") and not (xr[0] <= 0 <= xr[1] and yr[0] <= 0 <= yr[1]):
        raise ArtifactError("params_invalid")
    if mode == "find_intersection":
        assert intersection is not None  # noqa: S101 - set in the branch above
        half = step / 2
        if not (
            xr[0] <= intersection[0] <= xr[1]
            and yr[0] <= intersection[1] <= yr[1]
            and _on_lattice(intersection[0], half)
            and _on_lattice(intersection[1], half)
        ):
            raise ArtifactError("params_invalid")
    if mode in LINE_MODES or mode == "find_intersection":
        if any(_clip(ln, xr, yr) is None for ln in lines):
            raise ArtifactError("params_invalid")  # a line that never enters the plot cannot be read
    return Geometry(mode, step, xr, yr, axis, tuple(pts), labels, fixed, tuple(lines), target, intersection)


def resolve_params(item: Mapping[str, Any], mode: str | None = None) -> dict[str, Any]:
    """Params of `item['artifact']` (the bank item is the only source: the template adds no content), schema-validated."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    raw = dict(art.get("params") or {})
    if mode is not None:
        raw["mode"] = mode
    return validate_params(TEMPLATE_ID, {"schema_version": SCHEMA_VERSION, **raw})


# ---- start positions and the render payload ---------------------------------------------------------------------------------
def _start_handles(g: Geometry) -> list[Pt]:
    s = g.step
    cx = _round_to((g.xr[0] + g.xr[1]) / 2, s)
    cy = _round_to((g.yr[0] + g.yr[1]) / 2, s)
    if g.mode == "find_intersection":
        assert g.intersection is not None  # noqa: S101
        return [(cx + s, cy) if (cx, cy) == g.intersection else (cx, cy)]
    if g.mode == "build_line" and len(g.points) == 1:
        px, py = g.points[0]
        return [(px + s, py) if px + s <= g.xr[1] else (px - s, py)]
    while True:
        h1, h2 = (cx - s, cy), (cx + s, cy)
        if (h1 not in g.points and h2 not in g.points) or cy + s > g.yr[1]:
            return [h1, h2]
        cy += s


def _start_marker(g: Geometry) -> dict[str, Any]:
    seg = _clip(g.lines[0], g.xr, g.yr)
    assert seg is not None  # noqa: S101 - checked in resolve_geometry
    # D-S13-03: the start never sits on an axis (x = 0 or y = 0), so it shows no intercept the student is asked to read.
    line = g.lines[0]
    x = _ceil_to(seg[0], g.step)
    while x <= seg[2] and (x == 0 or line.m * x + line.b == 0):
        x += g.step
    if x > seg[2]:
        raise ArtifactError("params_invalid")
    return {"id": "m1", "x": _n(x), "y": _n(g.lines[0].m * x + g.lines[0].b), "on_segment": "l1"}


def _segment(lid: str, ln: Line, g: Geometry) -> dict[str, Any]:
    seg = _clip(ln, g.xr, g.yr)
    assert seg is not None  # noqa: S101
    return {"id": lid, "x1": _n(seg[0]), "y1": _n(seg[1]), "x2": _n(seg[2]), "y2": _n(seg[3])}


def format_tex(ln: Line) -> str:
    """`y = 2x + 5`: slope 1 prints `x`, -1 prints `-x`, intercept 0 is omitted, fractions as `\\frac{a}{b}`, true minus."""

    def num(v: Fraction) -> str:
        return str(v.numerator) if v.denominator == 1 else f"\\frac{{{v.numerator}}}{{{v.denominator}}}"

    if ln.m == 0:
        return f"y = {MINUS if ln.b < 0 else ''}{num(abs(ln.b))}"
    a = abs(ln.m)
    head = f"{MINUS if ln.m < 0 else ''}{'' if a == 1 else num(a)}x"
    if ln.b == 0:
        return f"y = {head}"
    return f"y = {head} {MINUS if ln.b < 0 else '+'} {num(abs(ln.b))}"


def _solution(g: Geometry) -> dict[str, Any]:
    out_lines: list[dict[str, Any]] = []
    for i, ln in enumerate(g.lines, 1):
        seg = _clip(ln, g.xr, g.yr)
        if seg is None:
            continue
        axis_points: list[dict[str, Any]] = []
        if ln.m != 0:
            if g.xr[0] <= 0 <= g.xr[1] and g.yr[0] <= ln.b <= g.yr[1]:
                axis_points.append({"axis": "y", "x": 0, "y": _n(ln.b)})
            xi = -ln.b / ln.m
            if g.xr[0] <= xi <= g.xr[1] and g.yr[0] <= 0 <= g.yr[1]:
                axis_points.append({"axis": "x", "x": _n(xi), "y": 0})
        out_lines.append(
            {
                "id": f"l{i}",
                "x1": _n(seg[0]),
                "y1": _n(seg[1]),
                "x2": _n(seg[2]),
                "y2": _n(seg[3]),
                "tex": format_tex(ln),
                "axis_points": axis_points,
            }
        )
    point = None
    if g.intersection is not None and g.xr[0] <= g.intersection[0] <= g.xr[1]:
        if g.yr[0] <= g.intersection[1] <= g.yr[1]:
            point = {"x": _n(g.intersection[0]), "y": _n(g.intersection[1])}
    return {"lines": out_lines, "point": point}


def build_render(g: Geometry) -> dict[str, Any]:
    """The client geometry (never copied from `params`). No m, b, equation, intercept or intersection before rung 4."""
    out: dict[str, Any] = {
        "x_range": _pair(g.xr),
        "y_range": _pair(g.yr),
        "grid_step": _n(g.step),
        "axis": {"x": g.axis[0], "y": g.axis[1]},
    }
    if g.mode == "show_solution":
        if g.points:
            out["points"] = _points(g)
        out["solution"] = _solution(g)
        return out
    out["snap"] = _n(g.step / 2 if g.mode in ("fit_line", "find_intersection") else g.step)
    if g.mode in ("build_line", "fit_line"):
        out["points"] = _points(g)
        out["fixed_slope"] = _n(g.fixed_slope) if g.fixed_slope is not None else None
    if g.mode in HANDLE_MODES:
        out["handles"] = [
            {"id": f"h{i}", "x": _n(h[0]), "y": _n(h[1])} for i, h in enumerate(_start_handles(g), 1)
        ]
    if g.mode in LINE_MODES or g.mode == "find_intersection":
        out["segments"] = [_segment(f"l{i}", ln, g) for i, ln in enumerate(g.lines, 1)]
    if g.mode in LINE_MODES:
        out["marker"] = _start_marker(g)
    return out


def _points(g: Geometry) -> list[dict[str, Any]]:
    return [
        {"label": g.labels[i] if i < len(g.labels) else None, "x": _n(p[0]), "y": _n(p[1])}
        for i, p in enumerate(g.points)
    ]


# ---- leak guard -------------------------------------------------------------------------------------------------------------
def _canonicals(answer: Any) -> list[str]:
    """Equation, ordered-pair and point-set strings of the item's answer (and each pair inside a point set)."""
    found: list[str] = []
    if isinstance(answer, Mapping):
        canon = answer.get("canonical")
        if isinstance(canon, str) and answer.get("type") in ("equation", "ordered_pair", "point_set"):
            found.append(canon)
            if answer.get("type") == "point_set":
                found += re.findall(r"\([^()]*\)", canon)
        for v in answer.values():
            if isinstance(v, Mapping):
                found += _canonicals(v)
    return found


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, Mapping):
        for k, v in value.items():
            yield str(k)
            yield from _keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from _keys(v)


canonical_strings = _canonicals  # shared with the other templates' leak guards
payload_keys = _keys


def leak_guard(item: Mapping[str, Any], payload: Mapping[str, Any]) -> None:
    """Before rung 4: the serialized payload holds no forbidden key and none of the item's canonical equation, ordered-pair or
    point-set strings. Bare numbers are not searched (the slope 2 is also a grid value)."""
    if FORBIDDEN_KEYS & set(_keys(payload)):
        raise ArtifactError("answer_leak_guard")
    flat = re.sub(r"\s+", "", json.dumps(payload, ensure_ascii=False))
    if any(re.sub(r"\s+", "", c) in flat for c in _canonicals(item.get("answer")) if c.strip()):
        raise ArtifactError("answer_leak_guard")


# ---- the session record ----------------------------------------------------------------------------------------------------
@dataclass
class FunctionGrapherArtifact:
    artifact_id: str
    mode: str
    lang: str
    # Server-only key material: repr=False so an accidental `%r` log never prints it (D-S10-05).
    geo: Geometry = field(repr=False)
    payload: dict[str, Any] = field(repr=False)
    error_lines: list[tuple[Line, str]] = field(default_factory=list, repr=False)  # (line, misconception id)
    error_pairs: list[tuple[Pt, str]] = field(default_factory=list, repr=False)
    attempts: int = 0
    locked: bool = False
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

    def _event(self, kind: str, result: str, mc_id: str | None, allow: Mapping[str, frozenset[str]]) -> Event:
        self.events += 1
        fields = {
            "template_id": TEMPLATE_ID,
            "kind": kind,
            "result": result,
            "attempt_n": self.attempts,
            "step_index": None,
            "mc_id": mc_id,  # a catalog id from the curriculum, never a value
        }
        return make_event(allow, "artifact_event", fields)

    def interaction(self, allow: Mapping[str, frozenset[str]]) -> Event:
        """A committed move: result none, no payload, no signal."""
        if self.mode == "show_solution":
            raise ArtifactError("params_invalid")
        return self._event("interaction", "none", None, allow)

    def reset(self, allow: Mapping[str, frozenset[str]]) -> Event:
        if self.mode not in HANDLE_MODES or self.locked:
            raise ArtifactError("params_invalid")  # a solved (locked) artifact cannot be reset (D-S13-01)
        return self._event("reset", "none", None, allow)

    def _coord(self, v: Any, snap: Fraction, lo: Fraction, hi: Fraction) -> Fraction:
        x = _fr(v)
        if not lo <= x <= hi or not _on_lattice(x, snap):
            raise ArtifactError("params_invalid")
        return x

    def _place(self, raw: Any, snap: Fraction) -> Pt:
        if not isinstance(raw, Sequence) or isinstance(raw, str) or len(raw) != 2:
            raise ArtifactError("params_invalid")
        g = self.geo
        return self._coord(raw[0], snap, *g.xr), self._coord(raw[1], snap, *g.yr)

    def submit(
        self,
        allow: Mapping[str, frozenset[str]],
        *,
        handles: Sequence[Sequence[Any]] | None = None,
        point: Sequence[Any] | None = None,
    ) -> tuple[str, Event]:
        """One committed answer; the coordinates are compared exactly and dropped. Returns (result, in-memory event)."""
        g = self.geo
        if self.locked or self.mode not in HANDLE_MODES:
            raise ArtifactError("params_invalid")
        snap = g.step / 2 if self.mode in ("fit_line", "find_intersection") else g.step
        mc_id: str | None = None
        if self.mode == "find_intersection":
            if point is None or handles:
                raise ArtifactError("params_invalid")
            p = self._place(point, snap)
            assert g.intersection is not None  # noqa: S101
            hits = (p[0] == g.intersection[0]) + (p[1] == g.intersection[1])
            result = _by_count(hits, 2)
            if result != "correct":
                mc_id = next((mc for pair, mc in self.error_pairs if pair == p), None)
        else:
            if point is not None or handles is None:
                raise ArtifactError("params_invalid")
            hs = [self._place(h, snap) for h in handles]
            if self.mode == "build_line" and len(g.points) == 1:
                if len(hs) != 1 or hs[0] == g.points[0]:
                    raise ArtifactError("params_invalid")
                assert g.fixed_slope is not None  # noqa: S101
                drawn = _through(g.points[0], hs[0])
                result = "correct" if drawn is not None and drawn.m == g.fixed_slope else "incorrect"
            else:
                if len(hs) != 2 or hs[0] == hs[1]:
                    raise ArtifactError("params_invalid")
                if self.mode == "fit_line" and hs[0][0] == hs[1][0]:
                    raise ArtifactError("params_invalid")  # a vertical drawn line cannot be submitted
                drawn = _through(hs[0], hs[1])
                if self.mode == "fit_line":
                    assert g.target is not None and drawn is not None  # noqa: S101
                    result = _by_count((drawn.m == g.target.m) + (drawn.b == g.target.b), 2)
                else:
                    cross = [
                        (hs[1][0] - hs[0][0]) * (p[1] - hs[0][1]) - (hs[1][1] - hs[0][1]) * (p[0] - hs[0][0])
                        == 0
                        for p in g.points
                    ]
                    result = _by_count(sum(cross), len(cross))
                if result != "correct" and drawn is not None:
                    mc_id = next((mc for ln, mc in self.error_lines if ln == drawn), None)
        self.attempts += 1
        self.locked = result == "correct"
        return result, self._event("answer_submitted", result, mc_id, allow)


def _by_count(hits: int, total: int) -> str:
    """All components right is `correct`, some is `partial` (D-S10-12 rule 1), none is `incorrect`."""
    return "correct" if hits == total else ("partial" if hits else "incorrect")


def build(
    item: Mapping[str, Any],
    lang: str,
    rung: int,
    *,
    mode: str | None = None,
    worked_example: bool = False,
) -> FunctionGrapherArtifact:
    """Gateway step: rung check, params validation, constraints, geometry, leak guard, record.

    `worked_example` (ADR-0007 Amendment 3, D4) is set only by the Orchestrator from server-side session state.
    """
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    chosen = mode if mode is not None else (art.get("params") or {}).get("mode")
    if not isinstance(chosen, str):
        raise ArtifactError("params_invalid")
    check_mode_for_rung(TEMPLATE_ID, chosen, rung, worked_example=worked_example)
    geo = resolve_geometry(resolve_params(item, chosen))
    payload = build_render(geo)
    rec = FunctionGrapherArtifact(f"a_{secrets.token_hex(4)}", chosen, lang, geo=geo, payload=payload)
    if chosen != "show_solution":
        leak_guard(item, rec.render())
    for e in item.get("common_errors") or []:
        if not e.get("mc_id"):
            continue
        for text in _strings(e.get("wrong_answer")):
            if (ln := parse_line(text)) is not None:
                rec.error_lines.append((ln, str(e["mc_id"])))
            elif (pair := parse_pair(text)) is not None:
                rec.error_pairs.append((pair, str(e["mc_id"])))
    return rec
