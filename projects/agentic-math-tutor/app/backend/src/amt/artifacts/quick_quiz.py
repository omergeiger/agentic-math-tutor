"""quick-quiz, server side (docs/artifacts/quick-quiz.md, ADR-0007).

`QuizArtifact` is the session-scoped, in-memory record. It resolves a curriculum item into params, builds the client render
payload (no key, no `correct`, no `mc_id`, no `why`, no curriculum option id), checks one committed answer, and produces the
content-free `artifact_event`: template name and result only (Q-C). Nothing is persisted and no student content is stored
or logged; the transient answer is compared and dropped.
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


def _number(text: str) -> Fraction | None:
    try:
        return Fraction(_norm(text).replace(",", "."))
    except (ValueError, ZeroDivisionError):
        return None


def answers_match(given: str, canonical: str) -> bool:
    """Numbers compare by value (`0.5` equals `1/2`); anything else by whitespace- and case-insensitive text."""
    a, b = _number(given), _number(canonical)
    if a is not None and b is not None:
        return a == b
    return _norm(given) == _norm(canonical)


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
    options: list[tuple[str, str, bool]] = field(
        default_factory=list
    )  # (option_id token, label, correct), server only
    canonical: str = ""
    solution: str = ""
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
        """One committed answer. Returns (result, stored event); the event holds the template name and the result only."""
        if self.locked or self.mode == "reveal_answer":
            raise ArtifactError("params_invalid")
        if self.mode == "multiple_choice":
            chosen = next((o for o in self.options if o[0] == option_id), None)
            if chosen is None:
                raise ArtifactError("params_invalid")
            result = "correct" if chosen[2] else "incorrect"
        else:
            if answer is None or not answer.strip() or len(answer) > 200:
                raise ArtifactError("params_invalid")
            result = "correct" if answers_match(answer, self.canonical) else "incorrect"
        self.attempts += 1
        self.locked = result == "correct"
        return result, make_event(allow, "artifact_event", {"template_id": TEMPLATE_ID, "result": result})


def build(
    item: Mapping[str, Any],
    lang: str,
    rung: int,
    *,
    mode: str | None = None,
    rng: Random | None = None,
    shuffle: bool = False,
) -> QuizArtifact:
    """Gateway step for a curriculum item: resolve and validate params, check the mode for the rung, build the record."""
    params = resolve_params(item)
    chosen_mode = mode or params["mode"]
    is_mc_item = item.get("format") == _MC_FORMAT
    check_mode_for_rung(TEMPLATE_ID, chosen_mode, rung, free_response=not is_mc_item)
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
        art.options = [
            (f"o_{secrets.token_hex(3)}", _label(c["label"], lang), bool(c.get("correct"))) for c in order
        ]
        art.solution = next(label for _, label, ok in art.options if ok)
    else:
        art.solution = f"${art.canonical}$" if art.canonical else ""
    return art
