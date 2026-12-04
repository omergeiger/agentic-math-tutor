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
from collections.abc import Mapping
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


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text.strip().lower().replace("$", "")).replace("*", "")


_PLAIN_NUMBER = re.compile(
    r"^[+-]?\d{1,30}(\.\d{1,30})?(/\d{1,30}(\.\d{1,30})?)?$"
)  # no exponent, no underscores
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
    norm = _norm(text).replace(",", ".")
    if len(norm) > 64 or not _PLAIN_NUMBER.match(norm):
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
    parts = _norm(text).replace(",", ".").split("=")
    return (parts[0], parts[1]) if len(parts) == 2 and all(parts) and len(text) <= 200 else None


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


def answers_match(given: str, canonical: str) -> bool:
    """Numbers compare by value (`0.5` equals `1/2`), equations by equivalence, anything else by normalised text."""
    a, b = _number(given), _number(canonical)
    if a is not None and b is not None:
        return a == b
    if _norm(given) == _norm(canonical):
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
            result, mc_id = "incorrect", None
            if answers_match(answer, self.canonical):
                result = "correct"
            else:
                mc_id = next((mc for wrong, mc in self.common_errors if answers_match(answer, wrong)), None)
                result = "partial" if mc_id else "incorrect"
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


def teacher_row(event: Mapping[str, Any], display_name: str) -> dict[str, str]:
    """Teacher-view projection (Amendment 3, Q-C): template display name and ONE result label, nothing else.

    `kind`, `attempt_n`, `step_index` and `mc_id` are not rendered here; a misconception shows only through its own row.
    `display_name` comes from the string table. Labels: correct, wrong, partial, reset, failed (for `artifact_failed`).
    """
    if event.get("event") == "artifact_failed":
        label = "failed"
    elif event.get("kind") == "reset":
        label = "reset"
    else:
        label = _RESULT_LABELS.get(str(event.get("result")), "")
    if not label:
        raise ArtifactError("params_invalid")
    return {"row": "artifact_interaction", "template": display_name, "result_label": label}
