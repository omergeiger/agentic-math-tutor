"""number-line, server side (docs/artifacts/number-line.md "Slice 12 spec", ADR-0007).

Modes built here: `mark_solution` (the student marks the solution set of an inequality) and `show_solution` (rung 4 or
worked-example mode: the ray and boundary are drawn). `locate_value` and `compare_points` validate against the schema but are
not built yet (`SUPPORTED_MODES`).

`NumberLineArtifact` is the session-scoped, in-memory record. It resolves a curriculum item into params, builds the client
render payload (range, step and variable only: never the solution or `closed`), grades one committed answer
`{boundary, closed, direction}` on the server, and produces the in-memory `artifact_event` (IDs, enums and counts only; the
boundary, closed and direction values are compared and dropped). The template never hints at the sign flip; its feedback is
one of three neutral lines the client owns, chosen from the result alone.
"""

from __future__ import annotations

import math
import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from amt.artifacts.registry import ArtifactError, check_mode_for_rung, validate_params
from amt.tutor.events import Event, make_event

TEMPLATE_ID = "number-line"
SCHEMA_VERSION = "0.1"
SUPPORTED_MODES = frozenset({"mark_solution", "show_solution"})
BOUNDARY_TOLERANCE = 1e-9  # exact for integers, within 1e-9 for decimals (spec: answer check)
MARGIN_TICKS = 2  # the range holds the boundary with at least this many ticks of margin on both sides
_INEQUALITY = re.compile(r"^([a-z]) (<=|>=|<|>) (-?\d{1,3}(?:\.\d{1,2})?)$")
_CLOSED_OPS = {"<=", ">="}
_LARGER_OPS = {">", ">="}


@dataclass(frozen=True)
class Inequality:
    """A parsed final inequality `<var> <op> <number>`."""

    variable: str
    op: str
    boundary: float

    @property
    def closed(self) -> bool:
        return self.op in _CLOSED_OPS

    @property
    def direction(self) -> str:
        return "larger" if self.op in _LARGER_OPS else "smaller"

    @property
    def triple(self) -> tuple[float, bool, str]:
        return (self.boundary, self.closed, self.direction)


def parse_inequality(text: str) -> Inequality:
    """Parse `x > -3` style text; anything else is `params_invalid` (never echoed)."""
    m = _INEQUALITY.match(text.strip().replace("−", "-"))
    if m is None:
        raise ArtifactError("params_invalid")
    return Inequality(m.group(1), m.group(2), float(m.group(3)))


def _same(a: float, b: float) -> bool:
    return abs(a - b) <= BOUNDARY_TOLERANCE


def _triples_equal(a: tuple[float, bool, str], b: tuple[float, bool, str]) -> bool:
    return _same(a[0], b[0]) and a[1] == b[1] and a[2] == b[2]


def grade(solution: Inequality, boundary: float, closed: bool, direction: str) -> str:
    """The result table of the spec: all three right is `correct`; a wrong boundary is `incorrect` whatever the other two say
    (a ray on a wrong boundary is not independently meaningful); a right boundary with a wrong `closed` or `direction` is
    `partial` (multi-part answer, D-S10-12 rule 1)."""
    if not _same(boundary, solution.boundary):
        return "incorrect"
    return "correct" if closed == solution.closed and direction == solution.direction else "partial"


def resolve_params(item: Mapping[str, Any], mode: str | None = None) -> dict[str, Any]:
    """Params of `item['artifact']` (the bank item is the only source: the template adds no content), validated against the
    schema plus the constraints the schema cannot state: `range[0] < range[1]`, `closed` agrees with the operator, and the
    boundary has at least two ticks of margin inside the range."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    raw = dict(art.get("params") or {})
    if mode is not None:
        raw["mode"] = mode
    params = validate_params(TEMPLATE_ID, {"schema_version": SCHEMA_VERSION, **raw})
    lo, hi = params["range"]
    step = params.get("step", 1)
    if not lo < hi:
        raise ArtifactError("params_invalid")
    if params["mode"] in SUPPORTED_MODES:
        sol = parse_inequality(params["solution"])
        if params["closed"] != sol.closed:
            raise ArtifactError("params_invalid")
        margin = MARGIN_TICKS * step
        if not (lo + margin <= sol.boundary <= hi - margin):
            raise ArtifactError("params_invalid")
    return params


def _num(value: float) -> int | float:
    return int(value) if float(value).is_integer() else value


@dataclass
class NumberLineArtifact:
    artifact_id: str
    mode: str
    lang: str
    lo: float
    hi: float
    step: float
    variable: str
    # Server-only key material: repr=False so an accidental `%r` log never prints it (D-S10-05).
    solution: Inequality = field(repr=False, default=Inequality("x", ">", 0.0))
    common_errors: list[tuple[tuple[float, bool, str], str]] = field(
        default_factory=list, repr=False
    )  # ((boundary, closed, direction), misconception id), only the entries that parse as a triple
    attempts: int = 0
    locked: bool = False

    def render(self) -> dict[str, Any]:
        """The client payload. `mark_solution` carries no solution, no `closed`, no `mc_id`; `show_solution` (rung 4 or
        worked-example mode) draws the ray, so it carries the shown set."""
        out: dict[str, Any] = {
            "artifact_id": self.artifact_id,
            "template_id": TEMPLATE_ID,
            "schema_version": SCHEMA_VERSION,
            "mode": self.mode,
            "range": [_num(self.lo), _num(self.hi)],
            "step": _num(self.step),
            "variable": self.variable,
        }
        if self.mode == "show_solution":
            out["shown"] = {
                "boundary": _num(self.solution.boundary),
                "closed": self.solution.closed,
                "direction": self.solution.direction,
            }
        return out

    def _event(self, kind: str, result: str, mc_id: str | None, allow: Mapping[str, frozenset[str]]) -> Event:
        fields = {
            "template_id": TEMPLATE_ID,
            "kind": kind,
            "result": result,
            "attempt_n": self.attempts,
            "step_index": None,
            "mc_id": mc_id,  # a catalog id from the curriculum, never a value
        }
        return make_event(allow, "artifact_event", fields)

    def submit(
        self,
        allow: Mapping[str, frozenset[str]],
        *,
        boundary: float | None,
        closed: bool | None,
        direction: str | None,
    ) -> tuple[str, Event]:
        """One committed answer. Returns (result, in-memory event); the event holds IDs, enums and counts only."""
        if self.locked or self.mode != "mark_solution":
            raise ArtifactError("params_invalid")
        if (
            boundary is None
            or isinstance(boundary, bool)
            or not math.isfinite(boundary)
            or not self.lo <= boundary <= self.hi
            or not isinstance(closed, bool)
            or direction not in ("smaller", "larger")
        ):
            raise ArtifactError("params_invalid")
        given = (float(boundary), closed, direction)
        result = grade(self.solution, *given)
        # mc_id only when the whole triple is a catalog common-error triple; the right answer never maps.
        mc_id = None
        if result != "correct":
            mc_id = next((mc for triple, mc in self.common_errors if _triples_equal(given, triple)), None)
        self.attempts += 1
        self.locked = result == "correct"
        return result, self._event("answer_submitted", result, mc_id, allow)

    def reset(self, allow: Mapping[str, frozenset[str]]) -> Event:
        """The student cleared their marks: a `reset` event (result none), no attempt counted, no signal."""
        if self.mode != "mark_solution":
            raise ArtifactError("params_invalid")
        return self._event("reset", "none", None, allow)


def build(
    item: Mapping[str, Any],
    lang: str,
    rung: int,
    *,
    mode: str | None = None,
    worked_example: bool = False,
) -> NumberLineArtifact:
    """Gateway step for a curriculum item: resolve and validate params, check the mode for the rung, build the record.

    `worked_example` (ADR-0007 Amendment 3, D4) is set only by the Orchestrator from server-side session state.
    """
    params = resolve_params(item, mode)
    chosen = params["mode"]
    if chosen not in SUPPORTED_MODES:
        raise ArtifactError("params_invalid")
    check_mode_for_rung(TEMPLATE_ID, chosen, rung, worked_example=worked_example)
    lo, hi = params["range"]
    art = NumberLineArtifact(
        f"a_{secrets.token_hex(4)}",
        chosen,
        lang,
        lo,
        hi,
        params.get("step", 1),
        params.get("variable", "x"),
        solution=parse_inequality(params["solution"]),
    )
    for e in item.get("common_errors") or []:
        if not (isinstance(e.get("wrong_answer"), str) and e.get("mc_id")):
            continue
        try:
            wrong = parse_inequality(e["wrong_answer"])
        except ArtifactError:
            continue  # not a (boundary, closed, direction) triple: it cannot be matched here
        art.common_errors.append((wrong.triple, str(e["mc_id"])))
    return art
