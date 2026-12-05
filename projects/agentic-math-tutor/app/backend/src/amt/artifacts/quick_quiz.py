"""quick-quiz, server side (docs/artifacts/quick-quiz.md, ADR-0007).

`QuizArtifact` is the session-scoped, in-memory record. It resolves a curriculum item into params, builds the client render
payload (no key, no `correct`, no `mc_id`, no `why`, no curriculum option id), checks one committed answer, and produces the
in-memory `artifact_event` (ADR-0007 Amendment 3): IDs, enums and counts only, never the answer, the chosen option or any
text. The teacher row is a separate projection (`teacher_row`): template display name plus one result label. Nothing is
persisted and no student content is stored or logged; the transient answer is compared and dropped.
"""

from __future__ import annotations

import re
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from random import Random
from typing import Any

from amt.artifacts.registry import ArtifactError, check_mode_for_rung, validate_params
from amt.tutor.events import Event, make_event

TEMPLATE_ID = "quick-quiz"
SCHEMA_VERSION = "0.1"
_MC_FORMAT = "multiple_choice"


def _label(raw: Mapping[str, str], lang: str) -> str:
    """A choice label is `{latex}` (math, language neutral) or `{he, en}` (text with its own `$...$` isolates)."""
    if "latex" in raw:
        return f"${raw['latex']}$"
    return str(raw[lang])


# Typographic glyphs from paste, phones and RTL keyboards, folded to ASCII before any comparison (D-S10-07).
_FOLD = str.maketrans(
    {
        "\u2212": "-",  # minus sign
        "\u2010": "-",  # hyphen
        "\u2011": "-",  # non-breaking hyphen
        "\u2012": "-",  # figure dash
        "\u2013": "-",  # en dash
        "\u2014": "-",  # em dash
        "\u05be": "-",  # Hebrew maqaf
        "\u00d7": "*",  # multiplication sign
        "\u00b7": "*",  # middle dot
        "\u22c5": "*",  # dot operator
        "\u2217": "*",  # asterisk operator
        "\u00f7": "/",  # division sign
        "\u2044": "/",  # fraction slash
        "\u2215": "/",  # division slash
    }
)


def _fold(text: str) -> str:
    return text.lower().replace("$", "").translate(_FOLD).replace("\u200f", "").replace("\u200e", "")


def _norm(text: str) -> str:
    """Plain-text comparison form: whitespace collapses to one space and is dropped only next to a non-word character,
    so `x > 3` equals `x>3` but `1 2` never equals `12` and `2*3` never equals `23` (D-S10-08)."""
    s = re.sub(r"\s+", " ", _fold(text).strip())
    return re.sub(r"\s*([^\w\s])\s*", r"\1", s)


_PLAIN_NUMBER = re.compile(
    r"^[+-]?\d{1,30}(\.\d{1,30})?(/\d{1,30}(\.\d{1,30})?)?$"
)  # no exponent, no underscores
_THOUSANDS = re.compile(r"^[+-]?[1-9]\d{0,2}(,\d{3})+$")  # 1,000 is a thousand, never a decimal one
_MAX_BITS = 4096  # bound on any intermediate value in the equation check (D-S10-01 class of stalls)
_MAX_POW = 4
_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?|[a-z]|[-+*/^()]")
_SAMPLES = [
    {"x": Fraction(2), "y": Fraction(3), "z": Fraction(5), "a": Fraction(7), "b": Fraction(11)},
    {"x": Fraction(-3), "y": Fraction(1, 2), "z": Fraction(4), "a": Fraction(-2), "b": Fraction(5)},
    {"x": Fraction(5), "y": Fraction(-7), "z": Fraction(-1), "a": Fraction(3), "b": Fraction(-4)},
    {"x": Fraction(1, 3), "y": Fraction(6), "z": Fraction(-8), "a": Fraction(9), "b": Fraction(2)},
]


def _number(text: str) -> Fraction | None:
    """A plain number or fraction. Inner spaces between digits are refused (`1 2` is not 12); `1,000` is a thousand and
    a lone comma otherwise a decimal point (`1,5`)."""
    norm = re.sub(r"\s*/\s*", "/", _fold(text).strip())
    if len(norm) > 64 or re.search(r"\s", norm):
        return None
    norm = norm.replace(",", "") if _THOUSANDS.match(norm) else norm.replace(",", ".")
    if not _PLAIN_NUMBER.match(norm):
        return None
    try:
        return Fraction(norm)
    except (ValueError, ZeroDivisionError):
        return None


class _ExprError(ValueError):
    pass


class _Expr:
    """Tiny arithmetic parser over Fractions for one side of an equation: + - * / ^(small integer), implicit product."""

    def __init__(self, text: str, env: Mapping[str, Fraction]) -> None:
        self.toks = _TOKEN_RE.findall(text)
        if "".join(self.toks) != text:
            raise _ExprError
        self.env, self.i, self.depth = env, 0, 0

    def peek(self) -> str:
        return self.toks[self.i] if self.i < len(self.toks) else ""

    def value(self) -> Fraction:
        v = self.sum()
        if self.i != len(self.toks):
            raise _ExprError
        return v

    def _check(self, v: Fraction) -> Fraction:
        if v.numerator.bit_length() > _MAX_BITS or v.denominator.bit_length() > _MAX_BITS:
            raise _ExprError
        return v

    def sum(self) -> Fraction:
        v = self.term()
        while self.peek() in ("+", "-"):
            op = self.toks[self.i]
            self.i += 1
            t = self.term()
            v = self._check(v + t if op == "+" else v - t)
        return v

    def term(self) -> Fraction:
        v = self.unary()
        while True:
            p = self.peek()
            if p in ("*", "/"):
                self.i += 1
                rhs = self.unary()
                if p == "/" and rhs == 0:
                    raise _ExprError
                v = self._check(v * rhs if p == "*" else v / rhs)
            elif p and (p[0].isalnum() or p == "("):  # implicit product: 2x, 3(x+1), (x)(y)
                v = self._check(v * self.unary())
            else:
                return v

    def unary(self) -> Fraction:
        if self.peek() in ("+", "-"):
            neg = self.toks[self.i] == "-"
            self.i += 1
            v = self.unary()
            return -v if neg else v
        return self.power()

    def power(self) -> Fraction:
        base = self.atom()
        if self.peek() == "^":
            self.i += 1
            tok = self.peek()
            if not tok.isdigit() or int(tok) > _MAX_POW:
                raise _ExprError
            self.i += 1
            if base == 0 and int(tok) == 0:
                raise _ExprError
            return self._check(base ** int(tok))
        return base

    def atom(self) -> Fraction:
        tok = self.peek()
        self.i += 1
        if tok == "(":
            self.depth += 1
            if self.depth > 20:
                raise _ExprError
            v = self.sum()
            if self.peek() != ")":
                raise _ExprError
            self.i += 1
            self.depth -= 1
            return v
        if tok and tok[0].isdigit():
            return Fraction(tok)
        if tok in self.env:
            return self.env[tok]
        raise _ExprError


def _sides(text: str) -> tuple[str, str] | None:
    """Split an equation into its two sides with whitespace removed, but only when no digit groups are separated by a
    space (`2 3x` is not `23x`)."""
    if len(text) > 200:
        return None
    folded = _fold(text).replace(",", ".")
    if re.search(r"[\d.]\s+[\d.]", folded):
        return None
    parts = re.sub(r"\s+", "", folded).split("=")
    return (parts[0], parts[1]) if len(parts) == 2 and all(parts) else None


def _equations_equivalent(given: str, canonical: str) -> bool | None:
    """True/False when both are one-equals-sign equations that parse; None when not applicable.

    Same solution set for the linear and low-degree forms students write: `f = lhs - rhs` of one is a nonzero constant
    multiple of the other at every sample point.
    """
    g, c = _sides(given), _sides(canonical)
    if g is None or c is None:
        return None
    ratio: Fraction | None = None
    try:
        for env in _SAMPLES:
            fg = _Expr(g[0], env).value() - _Expr(g[1], env).value()
            fc = _Expr(c[0], env).value() - _Expr(c[1], env).value()
            if fg == 0 or fc == 0:
                if fg != fc:
                    return False
                continue
            if ratio is None:
                ratio = fc / fg
            elif fc != ratio * fg:
                return False
    except _ExprError:
        return None
    return ratio is not None  # both identically zero is not a usable equation


_REL_SPLIT = re.compile(r"(<=|>=|<|>)")
_FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


def _ineq_parts(text: str) -> tuple[str, str, str] | None:
    """(lhs, relation, rhs) of a one-relation inequality, whitespace removed; None when it is not one (D-G44-06)."""
    if len(text) > 200:
        return None
    folded = _fold(text).replace(",", ".").replace("\u2264", "<=").replace("\u2265", ">=")
    if re.search(r"[\d.]\s+[\d.]", folded):
        return None
    parts = _REL_SPLIT.split(re.sub(r"\s+", "", folded))
    return (parts[0], parts[1], parts[2]) if len(parts) == 3 and parts[0] and parts[2] else None


def _inequalities_equivalent(given: str, canonical: str) -> bool | None:
    """True/False when both are one-relation inequalities that parse; None when not applicable.

    `f = lhs - rhs` of one must be a nonzero constant multiple `k` of the other at every sample point; a negative `k`
    flips the relation, so `3 < x` equals `x > 3` while `x >= 3`, `x < 3` and `x > 4` do not.
    """
    g, c = _ineq_parts(given), _ineq_parts(canonical)
    if g is None or c is None:
        return None
    ratio: Fraction | None = None
    try:
        for env in _SAMPLES:
            fg = _Expr(g[0], env).value() - _Expr(g[2], env).value()
            fc = _Expr(c[0], env).value() - _Expr(c[2], env).value()
            if fg == 0 or fc == 0:
                if fg != fc:
                    return False
                continue
            if ratio is None:
                ratio = fc / fg
            elif fc != ratio * fg:
                return False
    except _ExprError:
        return None
    if ratio is None:
        return False
    return (g[1] if ratio > 0 else _FLIP[g[1]]) == c[1]


def answers_match(given: str, canonical: str) -> bool:
    """Numbers compare by value (`0.5` equals `1/2`), equations and inequalities by equivalence, anything else by
    normalised text."""
    a, b = _number(given), _number(canonical)
    if a is not None and b is not None:
        return a == b
    if _norm(given) == _norm(canonical):
        return True
    if _inequalities_equivalent(given, canonical) is True:
        return True
    return _equations_equivalent(given, canonical) is True


def resolve_params(item: Mapping[str, Any]) -> dict[str, Any]:
    """Apply the problem-bank defaults to `item['artifact']` and validate (the curriculum validator does the same)."""
    art = item.get("artifact") or {}
    if art.get("template") != TEMPLATE_ID:
        raise ArtifactError("template_not_allowed")
    mode = art.get("mode") or ("multiple_choice" if item.get("choices") else "short_answer")
    params: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "source": art.get("source", "choices"),
    }
    answer = item.get("answer") or {}
    if answer.get("type") in {"number", "ordered_pair", "equation", "inequality"}:
        params["answer_type"] = answer["type"]
    return validate_params(TEMPLATE_ID, params)


@dataclass
class QuizArtifact:
    artifact_id: str
    mode: str
    lang: str
    stem: str
    # Server-only key material: repr=False so an accidental `%r` log never prints it (D-S10-05).
    options: list[tuple[str, str, bool]] = field(
        default_factory=list, repr=False
    )  # (option token, label, correct)
    canonical: str = field(default="", repr=False)
    solution: str = field(default="", repr=False)
    option_mc: dict[str, str] = field(default_factory=dict, repr=False)  # option token -> misconception id
    common_errors: list[tuple[str, str]] = field(
        default_factory=list, repr=False
    )  # (wrong answer, misconception id)
    attempts: int = 0
    locked: bool = False

    def render(self) -> dict[str, Any]:
        """The client payload: only what is needed to draw. Never the key, `correct`, `mc_id` or `why`."""
        out: dict[str, Any] = {
            "artifact_id": self.artifact_id,
            "template_id": TEMPLATE_ID,
            "schema_version": SCHEMA_VERSION,
            "mode": self.mode,
            "stem": self.stem,
        }
        if self.mode == "multiple_choice":
            out["options"] = [{"option_id": oid, "label": label} for oid, label, _ in self.options]
        if self.mode == "reveal_answer":
            out["reveal"] = self.solution
        return out

    def submit(
        self, allow: Mapping[str, frozenset[str]], *, option_id: str | None = None, answer: str | None = None
    ) -> tuple[str, Event]:
        """One committed answer. Returns (result, in-memory event); the event holds IDs, enums and counts only."""
        if self.locked or self.mode == "reveal_answer":
            raise ArtifactError("params_invalid")
        if self.mode == "multiple_choice":
            chosen = next((o for o in self.options if o[0] == option_id), None)
            if chosen is None:
                raise ArtifactError("params_invalid")
            result = "correct" if chosen[2] else "incorrect"
            mc_id = self.option_mc.get(chosen[0])
        else:
            if answer is None or not answer.strip() or len(answer) > 200:
                raise ArtifactError("params_invalid")
            # D-S10-12 (ladder doc 6c): a single answer is correct or incorrect, never partial; the misconception is
            # carried in mc_id and never changes the result label.
            result, mc_id = "incorrect", None
            if answers_match(answer, self.canonical):
                result = "correct"
            else:
                mc_id = next((mc for wrong, mc in self.common_errors if answers_match(answer, wrong)), None)
        self.attempts += 1
        self.locked = result == "correct"
        fields = {
            "template_id": TEMPLATE_ID,
            "kind": "answer_submitted",
            "result": result,
            "attempt_n": self.attempts,
            "step_index": None,
            "mc_id": mc_id,  # a catalog id from the curriculum, never an option id, text or value
        }
        return result, make_event(allow, "artifact_event", fields)


def build(
    item: Mapping[str, Any],
    lang: str,
    rung: int,
    *,
    mode: str | None = None,
    rng: Random | None = None,
    shuffle: bool = False,
    worked_example: bool = False,
) -> QuizArtifact:
    """Gateway step for a curriculum item: resolve and validate params, check the mode for the rung, build the record.

    `worked_example` (ADR-0007 Amendment 3, D4) is set only by the Orchestrator from server-side session state.
    """
    params = resolve_params(item)
    chosen_mode = mode or params["mode"]
    is_mc_item = item.get("format") == _MC_FORMAT
    check_mode_for_rung(
        TEMPLATE_ID, chosen_mode, rung, free_response=not is_mc_item, worked_example=worked_example
    )
    art = QuizArtifact(f"a_{secrets.token_hex(4)}", chosen_mode, lang, str(item["statement"][lang]))
    art.canonical = str((item.get("answer") or {}).get("canonical", ""))
    choices = list(item.get("choices") or [])
    if chosen_mode == "multiple_choice" or (chosen_mode == "reveal_answer" and choices):
        if not 2 <= len(choices) <= 4:
            raise ArtifactError("params_invalid")
        # AC-08.5 distractor rule: exactly one correct option, every distractor mapped to a misconception.
        if sum(1 for c in choices if c.get("correct")) != 1 or any(
            not c.get("correct") and not c.get("mc_id") for c in choices
        ):
            raise ArtifactError("params_invalid")
        order = list(choices)
        if shuffle:
            (rng or Random()).shuffle(order)  # noqa: S311 - option order, not security
        art.options = []
        for c in order:
            token = f"o_{secrets.token_hex(3)}"
            art.options.append((token, _label(c["label"], lang), bool(c.get("correct"))))
            if c.get("mc_id"):
                art.option_mc[token] = str(c["mc_id"])
        art.solution = next(label for _, label, ok in art.options if ok)
    else:
        art.solution = f"${art.canonical}$" if art.canonical else ""
        art.common_errors = [
            (str(e["wrong_answer"]), str(e["mc_id"]))
            for e in item.get("common_errors") or []
            if isinstance(e.get("wrong_answer"), str) and e.get("mc_id")
        ]
    return art


_RESULT_LABELS = {"correct": "correct", "incorrect": "wrong", "partial": "partial"}
# ladder-config `teacher_view_row_types` `result_label_map` (v0.8): internal label -> string-table label. The loader passes the
# curriculum's own map; this default only mirrors v0.8 for direct callers.
DEFAULT_LABEL_MAP = {
    "correct": "correct",
    "wrong": "wrong",
    "partial": "partial",
    "reset": "reset",
    "failed": "failed_to_render",
}
ROW_CAP_PER_PROBLEM = 8  # ladder-config `artifact_row_cap.max_artifact_rows_per_problem`


def teacher_row(
    event: Mapping[str, Any], display_name: str, label_map: Mapping[str, str] | None = None
) -> dict[str, str] | None:
    """Teacher-view projection (Amendment 3 and 4, Q-C): template display name and ONE result label, nothing else.

    A row exists only for an `answer_submitted` with result correct, incorrect or partial, a `reset`, or an `artifact_failed`.
    `interaction` and `step_completed` (result none) have no label, so they yield None (no row). `kind`, `attempt_n`,
    `step_index` and `mc_id` are never rendered here; a misconception shows only through its own row. `display_name` comes
    from the string table; `label_map` is the curriculum `result_label_map`.
    """
    name = event.get("event")
    if name == "artifact_failed":
        label = "failed"
    elif name == "artifact_event" and event.get("kind") == "reset":
        label = "reset"
    elif name == "artifact_event" and event.get("kind") == "answer_submitted":
        label = _RESULT_LABELS.get(str(event.get("result")), "")
    else:
        label = ""
    shown = (label_map or DEFAULT_LABEL_MAP).get(label) if label else None
    if not shown:
        return None
    return {"row": "artifact_interaction", "template": display_name, "result_label": shown}


def teacher_rows(
    events: Sequence[Mapping[str, Any]],
    names: Mapping[str, str],
    label_map: Mapping[str, str] | None = None,
    cap: int = ROW_CAP_PER_PROBLEM,
) -> list[dict[str, Any]]:
    """The artifact rows of a session's events, in order. `names` maps template_id to its display name (an unknown template
    has no row). More than `cap` labelled rows in one problem collapse into one row with a count."""
    rows: list[dict[str, Any]] = []
    count = 0
    overflow: dict[str, Any] | None = None
    for e in events:
        if e.get("event") == "problem_started":
            count, overflow = 0, None
            continue
        name = names.get(str(e.get("template_id")))
        row = None if name is None else teacher_row(e, name, label_map)
        if row is None:
            continue
        count += 1
        if count <= cap:
            rows.append(row)
        elif overflow is None:
            overflow = {"row": row["row"], "template": row["template"], "count": 1}
            rows.append(overflow)
        else:
            overflow["count"] += 1
    return rows
