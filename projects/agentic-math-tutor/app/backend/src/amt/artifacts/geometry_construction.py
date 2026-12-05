"""geometry-construction, server side (docs/artifacts/geometry-construction.md "First build scope", ADR-0007).

Modes built here: `label_legs_and_hypotenuse` (the student marks each side of a right triangle as a leg or the hypotenuse),
`mark_corresponding_parts` (the student pairs the vertices of two congruent triangles) and `show_solution` (rung 4 or
worked-example mode: the answer is drawn on the same figure). The other modes of the schema (`find_missing_side`,
`find_height`, `compare_triangles`, `construct_both_with_given_data`) are a known scope cut: `SUPPORTED_MODES` does not list
them, the planner treats an item with such a mode as "no artifact" (text only, no `artifact_failed` event).

The server is the source of truth. The client payload carries the figure's labels, the right-angle vertex, the given sides, the
NAME of the unknown side and the drawing coordinates only: never the role of a side, the unknown's value or the
correspondence (a leak guard checks it). The student's marks are compared and dropped; a stored event holds IDs, enums and
counts only. Drawn lengths of the unknown side are in the coordinates (an accepted residual, spec section 3).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from amt.artifacts.function_grapher import payload_keys
from amt.artifacts.registry import ArtifactError, check_mode_for_rung, validate_params
from amt.tutor.events import Event, make_event

TEMPLATE_ID = "geometry-construction"
SCHEMA_VERSION = "0.1"
LABEL_MODE = "label_legs_and_hypotenuse"
PAIR_MODE = "mark_corresponding_parts"
SUPPORTED_MODES = frozenset({LABEL_MODE, PAIR_MODE, "show_solution"})
MAX_EVENTS_PER_ARTIFACT = 60
# `interaction` events stop below the cap so a Check and a Reset can still be recorded
MAX_INTERACTION_EVENTS = 40
FORBIDDEN_KEYS = frozenset(
    {
        "roles",
        "role",
        "hypotenuse",
        "legs",
        "correspondence",
        "pairs",
        "solution",
        "answer",
        "values",
        "canonical",
    }
)
# Catalog ids the first build attaches (only when the item lists them in `common_errors`, spec section 2).
ROLE_MC = "MC-pythagoras-leg-hypotenuse-swapped"
PAIR_MC = "MC-vertex-correspondence-mismatch"
ROLES = ("leg", "hypotenuse")

Pt = tuple[float, float]


# ---- params and constraints --------------------------------------------------------------------------------------------------
def _side(key: str) -> str:
    """The canonical (sorted) form of a side key: `BA` and `AB` are the same side."""
    return "".join(sorted(key))


def _fr(v: Any) -> Fraction:
    if isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v):
        raise ArtifactError("params_invalid")
    return Fraction(str(v))


@dataclass(frozen=True)
class Triangle:
    labels: str
    right_angle_at: str | None
    sides: Mapping[str, Fraction]  # given sides, canonical keys
    unknown: str | None  # canonical key

    @property
    def all_sides(self) -> list[str]:
        a, b, c = self.labels[0], self.labels[1], self.labels[2]
        return [_side(a + b), _side(b + c), _side(a + c)]

    @property
    def hypotenuse(self) -> str:
        """The side opposite the right angle (derived, server-only)."""
        if self.right_angle_at is None:
            raise ArtifactError("params_invalid")
        return _side("".join(c for c in self.labels if c != self.right_angle_at))


def resolve_params(item: Mapping[str, Any], mode: str | None = None) -> dict[str, Any]:
    """Params of `item['artifact']` (the bank item is the only source), schema-validated. The bank form carries `mode`."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    raw = dict(art.get("params") or {})
    if mode is not None:
        raw["mode"] = mode
    return validate_params(TEMPLATE_ID, {"schema_version": SCHEMA_VERSION, **raw})


def _triangle(raw: Mapping[str, Any]) -> Triangle:
    labels = str(raw["labels"])
    if len(set(labels)) != 3:
        raise ArtifactError("params_invalid")
    right = raw.get("right_angle_at")
    if right is not None and right not in labels:
        raise ArtifactError("params_invalid")
    allowed = {_side(labels[0] + labels[1]), _side(labels[1] + labels[2]), _side(labels[0] + labels[2])}
    sides: dict[str, Fraction] = {}
    for key, v in (raw.get("sides") or {}).items():
        k = _side(key)
        if k not in allowed or k in sides:
            raise ArtifactError("params_invalid")  # a side of another figure, or the same side twice
        sides[k] = _fr(v)
    unknown = None
    if raw.get("unknown") is not None:
        unknown = _side(str(raw["unknown"]))
        if unknown not in allowed or unknown in sides:
            raise ArtifactError("params_invalid")  # `unknown` names a side without a length
    return Triangle(labels, None if right is None else str(right), sides, unknown)


def _pythagoras(t: Triangle) -> Fraction | None:
    """Check the right triangle's data against Pythagoras. All three sides given: must agree exactly. Two given and the third
    `unknown`: the unknown must be a positive length. Returns the unknown's squared length (server-only), else None."""
    if t.right_angle_at is None:
        raise ArtifactError("params_invalid")
    hyp = t.hypotenuse
    legs = [s for s in t.all_sides if s != hyp]
    if len(t.sides) == 3 and t.unknown is None:
        if t.sides[hyp] ** 2 != sum(t.sides[leg] ** 2 for leg in legs):
            raise ArtifactError("params_invalid")
        return None
    if len(t.sides) != 2 or t.unknown is None:
        raise ArtifactError("params_invalid")
    if t.unknown == hyp:
        return Fraction(sum((t.sides[leg] ** 2 for leg in legs), Fraction(0)))
    leg_given = next(leg for leg in legs if leg != t.unknown)
    sq = t.sides[hyp] ** 2 - t.sides[leg_given] ** 2
    if sq <= 0:
        raise ArtifactError("params_invalid")
    return sq


def _triangle_inequality(sides: Mapping[str, Fraction]) -> bool:
    a, b, c = sorted(sides.values())
    return a > 0 and a + b > c


@dataclass(frozen=True)
class Problem:
    mode: str
    triangles: tuple[Triangle, ...]
    correspondence: tuple[tuple[str, str], ...]  # server-only (answer key of the pairing mode)
    unknown_sq: Fraction | None  # server-only (squared length of the unknown side, labelling mode)


def resolve_problem(params: Mapping[str, Any], figure_mode: str) -> Problem:
    """First-build subset of the spec's constraints (section 3). Any failure is `params_invalid`.

    `figure_mode` is the figure that is drawn: `show_solution` reuses the figure of the item's own mode."""
    tris = tuple(_triangle(t) for t in params.get("triangles") or [])
    letters = [c for t in tris for c in t.labels]
    if len(set(letters)) != len(letters) or params.get("rectangles"):
        raise ArtifactError(
            "params_invalid"
        )  # vertex letters unique across figures; rectangles are not built yet
    if figure_mode == LABEL_MODE:
        if len(tris) != 1 or params.get("correspondence"):
            raise ArtifactError("params_invalid")
        return Problem(figure_mode, tris, (), _pythagoras(tris[0]))
    if figure_mode == PAIR_MODE:
        if len(tris) != 2 or len(tris[0].sides) != 3 or tris[0].unknown or tris[1].unknown:
            raise ArtifactError("params_invalid")
        if not _triangle_inequality(tris[0].sides):
            raise ArtifactError("params_invalid")
        pairs = tuple((str(a), str(b)) for a, b in params.get("correspondence") or [])
        if (
            {a for a, _ in pairs} != set(tris[0].labels)
            or {b for _, b in pairs} != set(tris[1].labels)
            or len(pairs) != 3
        ):
            raise ArtifactError("params_invalid")  # a bijection between the two label sets
        image = dict(pairs)
        for key, v in tris[1].sides.items():  # the copy's given sides must agree with the first triangle's
            back = _side("".join(next(a for a in image if image[a] == c) for c in key))
            if tris[0].sides.get(back) != v:
                raise ArtifactError("params_invalid")
        return Problem(figure_mode, tris, pairs, None)
    raise ArtifactError("params_invalid")


# ---- the drawing -------------------------------------------------------------------------------------------------------------
def _rotate(p: Pt, quarter_turns: int) -> Pt:
    x, y = p
    for _ in range(quarter_turns % 4):
        x, y = -y, x
    return (x, y)


def _quarter_turns(item_id: str) -> int:
    """0, 90, 180 or 270 degrees from the item id (never from the language, so `he` and `en` draw the same figure)."""
    return hashlib.sha256(item_id.encode("utf-8")).digest()[0] % 4


def _leg_points(t: Triangle, unknown_sq: Fraction | None) -> dict[str, Pt]:
    """The right triangle with the right angle at the origin, one leg along +x and the other along -y (up on screen)."""
    hyp = t.hypotenuse
    legs = [s for s in t.all_sides if s != hyp]
    length: dict[str, float] = {}
    for key in t.all_sides:
        if key in t.sides:
            length[key] = float(t.sides[key])
        elif key == t.unknown and unknown_sq is not None:
            length[key] = math.sqrt(float(unknown_sq))
    r = t.right_angle_at
    if r is None:
        raise ArtifactError("params_invalid")
    pts: dict[str, Pt] = {r: (0.0, 0.0)}
    first, second = legs
    for key, axis in ((first, (1.0, 0.0)), (second, (0.0, -1.0))):
        other = next(c for c in key if c != r)
        pts[other] = (axis[0] * length[key], axis[1] * length[key])
    return pts


def _triangle_points(sides: Mapping[str, Fraction], labels: str) -> dict[str, Pt]:
    """A scalene or any triangle from three sides: first vertex at the origin, second on +x, third above the base."""
    a, b, c = labels[0], labels[1], labels[2]
    ab, ac, bc = (float(sides[_side(a + b)]), float(sides[_side(a + c)]), float(sides[_side(b + c)]))
    x = (ac * ac + ab * ab - bc * bc) / (2 * ab)
    y = math.sqrt(max(ac * ac - x * x, 0.0))
    return {a: (0.0, 0.0), b: (ab, 0.0), c: (x, -y)}


def _x_ranks(pts: Mapping[str, Pt]) -> dict[str, int]:
    order = sorted(pts, key=lambda k: (round(pts[k][0], 6), round(pts[k][1], 6)))
    return {k: i for i, k in enumerate(order)}


def _copy_points(
    pts: Mapping[str, Pt], image: Mapping[str, str], turns: Sequence[int]
) -> dict[str, Pt] | None:
    """The congruent copy: the first rotation (of `turns`, in quarter turns) for which no vertex of the copy has the same
    left-to-right rank as its partner (so pairing by position is always a wrong pairing, spec section 2)."""
    for q in turns:
        moved = {image[k]: _rotate(p, q) for k, p in pts.items()}
        ra, rb = _x_ranks(pts), _x_ranks(moved)
        if all(ra[k] != rb[image[k]] for k in pts):
            return moved
    return None


VIEW_W_ONE = 320.0
VIEW_W_TWO = 520.0
VIEW_H = 240.0
PAD = 40.0
GAP = 48.0


def _fit(groups: Sequence[Mapping[str, Pt]], width: float) -> list[dict[str, list[float]]]:
    """Scale all groups together (one scale, so the figures stay to scale) into the view box, side by side with a gap."""
    boxes = []
    for g in groups:
        xs = [p[0] for p in g.values()]
        ys = [p[1] for p in g.values()]
        boxes.append((min(xs), max(xs), min(ys), max(ys)))
    total_w = sum(b[1] - b[0] for b in boxes)
    max_h = max(b[3] - b[2] for b in boxes)
    avail_w = width - 2 * PAD - GAP * (len(groups) - 1)
    avail_h = VIEW_H - 2 * PAD
    scale = min(avail_w / total_w if total_w else math.inf, avail_h / max_h if max_h else math.inf)
    content_w = total_w * scale + GAP * (len(groups) - 1)
    x0 = (width - content_w) / 2
    out: list[dict[str, list[float]]] = []
    for g, (lo_x, hi_x, lo_y, hi_y) in zip(groups, boxes, strict=True):
        oy = (VIEW_H - (hi_y - lo_y) * scale) / 2
        out.append(
            {
                k: [round(x0 + (p[0] - lo_x) * scale, 1), round(oy + (p[1] - lo_y) * scale, 1)]
                for k, p in g.items()
            }
        )
        x0 += (hi_x - lo_x) * scale + GAP
    return out


def _num(v: Fraction) -> int | float:
    return int(v) if v.denominator == 1 else float(v)


def _figure(t: Triangle, coords: Mapping[str, list[float]]) -> dict[str, Any]:
    fig: dict[str, Any] = {
        "labels": t.labels,
        "vertices": {k: coords[k] for k in t.labels},
        "sides": {k: _num(v) for k, v in sorted(t.sides.items())},
    }
    if t.right_angle_at is not None:
        fig["right_angle_at"] = t.right_angle_at
    if t.unknown is not None:
        fig["unknown"] = t.unknown  # the NAME only; the drawing shows "?"
    return fig


def build_render(problem: Problem, item_id: str) -> dict[str, Any]:
    """The client payload: figures with layout coordinates; no role, no unknown value, no correspondence."""
    if problem.mode == LABEL_MODE:
        t = problem.triangles[0]
        pts = {k: _rotate(p, _quarter_turns(item_id)) for k, p in _leg_points(t, problem.unknown_sq).items()}
        (coords,) = _fit([pts], VIEW_W_ONE)
        return {"view": {"w": VIEW_W_ONE, "h": VIEW_H}, "figures": [_figure(t, coords)]}
    first, second = problem.triangles
    image = dict(problem.correspondence)
    base = _triangle_points(first.sides, first.labels)
    start = 1 if _quarter_turns(item_id) % 2 == 0 else 3  # a quarter turn either way, from the item id
    moved = _copy_points(base, image, (start, 4 - start))
    if moved is None:
        raise ArtifactError(
            "params_invalid"
        )  # no layout keeps pairing by position wrong: refuse, never ship it
    left, right = _fit([base, moved], VIEW_W_TWO)
    return {
        "view": {"w": VIEW_W_TWO, "h": VIEW_H},
        "figures": [_figure(first, left), _figure(second, right)],
    }


def solution_render(problem: Problem) -> dict[str, Any]:
    """What `show_solution` adds to the figure (rung 4 or worked-example mode): the answer, never a length."""
    if problem.mode == LABEL_MODE:
        t = problem.triangles[0]
        return {
            "hypotenuse": t.hypotenuse,
            "legs": [s for s in t.all_sides if s != t.hypotenuse],
        }
    return {"pairs": [list(p) for p in problem.correspondence]}


def leak_guard(payload: Mapping[str, Any], problem: Problem) -> None:
    """Before rung 4: no forbidden key, the unknown side has no length in the payload, and nothing names a role or a pair."""
    if FORBIDDEN_KEYS & set(payload_keys(payload)):
        raise ArtifactError("answer_leak_guard")
    for fig in payload.get("figures", []):
        if fig.get("unknown") in fig.get("sides", {}):
            raise ArtifactError("answer_leak_guard")
    flat = json.dumps(payload, ensure_ascii=False).lower()
    if re.search(r"hypotenuse|leg|correspond", flat):
        raise ArtifactError("answer_leak_guard")


# ---- the session record ------------------------------------------------------------------------------------------------------
@dataclass
class GeometryConstructionArtifact:
    artifact_id: str
    mode: str  # the mode asked for (`show_solution` included)
    lang: str
    # Server-only: the problem holds the answer key (repr=False, D-S10-05).
    problem: Problem = field(repr=False)
    payload: dict[str, Any] = field(repr=False)
    mc_id: str | None = field(default=None, repr=False)
    attempts: int = 0
    locked: bool = False
    events: int = 0

    def render(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "template_id": TEMPLATE_ID,
            "schema_version": SCHEMA_VERSION,
            "mode": self.mode,
            "figure_mode": self.problem.mode,
            **self.payload,
        }

    @property
    def over_cap(self) -> bool:
        """At most 60 events per artifact; the rest are ignored with `{"result": "none"}` (no error)."""
        return self.events >= MAX_EVENTS_PER_ARTIFACT

    @property
    def interaction_capped(self) -> bool:
        """From the 41st event on, `interaction` is ignored (`{"result": "none"}`, no event); answers and resets go to 60."""
        return self.events >= MAX_INTERACTION_EVENTS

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

    def _acts(self) -> None:
        if self.mode == "show_solution" or self.locked:
            raise ArtifactError("params_invalid")

    def interaction(self, allow: Mapping[str, frozenset[str]]) -> Event:
        """A mark or a pair was created, moved or removed: nothing evaluated, only the pause resets."""
        self._acts()
        return self._event("interaction", "none", None, allow)

    def reset(self, allow: Mapping[str, frozenset[str]]) -> Event:
        """The marks were cleared. A solved artifact cannot be reset (D-S13-01)."""
        self._acts()
        return self._event("reset", "none", None, allow)

    def submit_roles(
        self, allow: Mapping[str, frozenset[str]], *, roles: Mapping[str, str]
    ) -> tuple[str, list[Event]]:
        """The labelling check. All three right is `correct` (and a `step_completed` event for step 0); anything else is
        `partial`: this mode never produces `incorrect` (spec section 2, open item 4)."""
        self._acts()
        if self.problem.mode != LABEL_MODE:
            raise ArtifactError("params_invalid")
        t = self.problem.triangles[0]
        given = {_side(k): v for k, v in roles.items()}
        if len(given) != 3 or set(given) != set(t.all_sides) or not set(given.values()) <= set(ROLES):
            raise ArtifactError("params_invalid")  # not an attempt
        if sum(1 for v in given.values() if v == "hypotenuse") != 1:
            raise ArtifactError("params_invalid")  # exactly one hypotenuse (review ruling 4): not an attempt
        right = sum(1 for k, v in given.items() if (v == "hypotenuse") == (k == t.hypotenuse))
        result = "correct" if right == 3 else "partial"
        self.attempts += 1
        events = [self._event("answer_submitted", result, None if result == "correct" else self.mc_id, allow)]
        if result == "correct":
            self.locked = True
            events.append(self._event("step_completed", "correct", None, allow, 0))
        return result, events

    def submit_pairs(
        self, allow: Mapping[str, frozenset[str]], *, pairs: Sequence[tuple[str, str]]
    ) -> tuple[str, list[Event]]:
        """The pairing check: 3 right `correct`, 1 or 2 `partial`, 0 `incorrect` (counts toward wrong_streak)."""
        self._acts()
        if self.problem.mode != PAIR_MODE:
            raise ArtifactError("params_invalid")
        a, b = self.problem.triangles
        if (
            len(pairs) != 3
            or {x for x, _ in pairs} != set(a.labels)
            or {y for _, y in pairs} != set(b.labels)
        ):
            raise ArtifactError("params_invalid")  # not a bijection: not an attempt
        key = set(self.problem.correspondence)
        right = sum(1 for p in pairs if p in key)
        result = "correct" if right == 3 else ("partial" if right else "incorrect")
        self.attempts += 1
        if result == "correct":
            self.locked = True
        return result, [
            self._event("answer_submitted", result, None if result == "correct" else self.mc_id, allow)
        ]


def build(
    item: Mapping[str, Any],
    lang: str,
    rung: int,
    *,
    mode: str | None = None,
    worked_example: bool = False,
) -> GeometryConstructionArtifact:
    """Gateway step: mode support, rung check, params and constraints, payload, leak guard, record. `worked_example` is set
    only by the Orchestrator from server-side session state (ADR-0007 Amendment 3). A mode that is not built raises
    `params_invalid`; the planner filters those out before calling (`eligible`), so no `artifact_failed` is logged for them."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    own = str((art.get("params") or {}).get("mode", ""))
    chosen = mode if mode is not None else own
    if own not in SUPPORTED_MODES - {"show_solution"} or chosen not in (own, "show_solution"):
        raise ArtifactError("params_invalid")
    check_mode_for_rung(TEMPLATE_ID, chosen, rung, worked_example=worked_example)
    problem = resolve_problem(resolve_params(item, own), own)
    payload = build_render(problem, str(item.get("id", "")))
    if chosen == "show_solution":
        payload["solution"] = solution_render(problem)
    else:
        leak_guard(payload, problem)
    rec = GeometryConstructionArtifact(
        f"a_{secrets.token_hex(4)}", chosen, lang, problem=problem, payload=payload
    )
    wanted = ROLE_MC if own == LABEL_MODE else PAIR_MC
    if any(e.get("mc_id") == wanted for e in item.get("common_errors") or []):
        rec.mc_id = wanted
    return rec


def eligible(item: Mapping[str, Any], mode: str | None = None) -> bool:
    """True when the item's artifact is a geometry figure of a built mode (the planner offers only those; any other mode is a
    known scope cut and means text only)."""
    art = item.get("artifact") or {}
    own = (art.get("params") or {}).get("mode")
    return (
        art.get("template") == TEMPLATE_ID
        and own in SUPPORTED_MODES - {"show_solution"}
        and (mode is None or mode in SUPPORTED_MODES)
    )
