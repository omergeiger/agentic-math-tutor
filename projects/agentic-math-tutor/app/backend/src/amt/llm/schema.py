"""Structured tutor reply (the model's JSON output) and its validation.

The model proposes: message, rung, signals, misconception id, artifact request, and how it read the student's answer. The server
disposes: the ladder state, the signal counters and every correctness verdict are computed by the engine and SymPy, so this
module only checks that the proposal is well formed, inside the allow-lists loaded from curriculum data, not above the ladder's
rung, consistent with the SymPy verdict, and free of the answer. Anything else is rejected and the caller falls back.
Rejection reasons are fixed codes: never the model text or the student's text.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

MAX_MESSAGE_CHARS = 900
_ID = r"^[A-Za-z0-9_.:-]{1,64}$"

REPLY_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["message", "rung", "signals", "misconception_id", "artifact_request", "verdict_claim"],
    "properties": {
        "message": {"type": "string"},
        "rung": {"type": "integer"},
        "signals": {"type": "array", "items": {"type": "string"}},
        "misconception_id": {"type": ["string", "null"]},
        "artifact_request": {
            "anyOf": [
                {"type": "null"},
                {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["template"],
                    "properties": {"template": {"type": "string"}},
                },
            ]
        },
        "verdict_claim": {"type": "string", "enum": ["correct", "incorrect", "none"]},
    },
}


class ArtifactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template: str = Field(pattern=_ID)


class TutorReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    rung: int = Field(ge=1, le=4)
    signals: list[str] = Field(default_factory=list, max_length=4)
    misconception_id: str | None = Field(default=None, pattern=_ID)
    artifact_request: ArtifactRequest | None = None
    verdict_claim: Literal["correct", "incorrect", "none"] = "none"


class ReplyInvalid(ValueError):
    """Carries a fixed reason code only."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class ReplyContext:
    """Everything the validator checks against; built per turn from curriculum data and the engine state."""

    rung: int  # the ladder's rung now; a reply may not claim a higher one
    verdict: str  # SymPy/checker verdict on the student's answer: correct | incorrect | none
    signal_ids: frozenset[str]
    misconception_ids: frozenset[str]  # catalog entries linked to the current skill
    templates: frozenset[str]  # artifact templates the current skill allows
    canonical_answer: str
    statement: str


def _norm(text: str) -> str:
    return re.sub(r"[\s$\\{}]+", "", text).lower().replace("−", "-")


_LATEX_REL = (
    (r"\\geqslant", "\u2265"),
    (r"\\leqslant", "\u2264"),
    (r"\\geq", "\u2265"),
    (r"\\leq", "\u2264"),
    (r"\\ge", "\u2265"),
    (r"\\le", "\u2264"),
    (r"\\gt", ">"),
    (r"\\lt", "<"),
    (r"&gt;", ">"),
    (r"&lt;", "<"),
)
_GT_WORDS = (
    r"greater|more than|bigger|larger|above|exceeds?|over|at least|no less|no fewer|"
    r"\u05d2\u05d3\u05d5\u05dc|\u05de\u05e2\u05dc|\u05dc\u05e4\u05d7\u05d5\u05ea|\u05d9\u05d5\u05ea\u05e8 \u05de|\u05d2\u05d1\u05d5\u05d4"
)
_LT_WORDS = (
    r"less|smaller|fewer|below|under|at most|no more|"
    r"\u05e7\u05d8\u05df|\u05e7\u05d8\u05e0\u05d4|\u05de\u05ea\u05d7\u05ea|\u05dc\u05db\u05dc \u05d4\u05d9\u05d5\u05ea\u05e8|\u05e4\u05d7\u05d5\u05ea \u05de|\u05e0\u05de\u05d5\u05da"
)
_GAP = r"[^\d.!?\n]{0,24}"  # filler inside one sentence, e.g. " is ", " \u05d2\u05d3\u05d5\u05dc \u05de-"
_NUM_END = r"(?![\d]|\.\d)"
_BIDI = dict.fromkeys(map(ord, "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"))
_NUM_WORDS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty"
).split()


def _relation_leak(message: str, canonical: str) -> bool:
    """Inequality answers (`x>3`, `x<=-2`) stated as words (English or Hebrew), `\\gt`/`\\lt` forms, `\u2265` or reversed (`3<x`).
    Strictness is ignored: "at least 3" still gives away the boundary of `x>3`."""
    m = re.fullmatch(
        r"\s*([A-Za-z])\s*(>=|<=|>|<|\u2265|\u2264)\s*(-?\d+(?:\.\d+)?)\s*", canonical.replace("\u2212", "-")
    )
    if not m:
        return False
    var, op, num = m.group(1), m.group(2), re.escape(m.group(3))
    key_words, other_words = (_GT_WORDS, _LT_WORDS) if op in (">", ">=", "\u2265") else (_LT_WORDS, _GT_WORDS)
    key_sym, other_sym = (">\u2265", "<\u2264") if key_words is _GT_WORDS else ("<\u2264", ">\u2265")
    v = rf"(?<![\w\\]){re.escape(var)}(?!\w)"
    word = (
        _NUM_WORDS[int(num)] if num.isdigit() and int(num) < len(_NUM_WORDS) else None
    )  # "greater than three"
    n = rf"(?<![\w.])(?:{num}{_NUM_END}" + (rf"|{word}(?![A-Za-z]))" if word else ")")
    msg = message.translate(_BIDI).replace(
        "\u2212", "-"
    )  # bidi marks sit between symbol and number in Hebrew text
    for latex, sym in _LATEX_REL:
        msg = re.sub(latex + r"(?![A-Za-z])", f" {sym} ", msg)
    patterns = (
        rf"{v}\s*[{key_sym}]=?\s*{n}",  # x > 3, x >= 3
        rf"{n}\s*[{other_sym}]=?\s*{v}",  # 3 < x
        rf"{v}{_GAP}(?:{key_words}){_GAP}{n}",  # x is greater than 3, x \u05d2\u05d3\u05d5\u05dc \u05de-3
        rf"{n}{_GAP}(?:{other_words}){_GAP}{v}",  # 3 is less than x
        rf"{v}{_GAP}{n}\s+{'or more' if key_words is _GT_WORDS else 'or less'}",  # x is 3 or more
    )
    return any(re.search(p, msg, re.IGNORECASE) for p in patterns)


def leaks_answer(message: str, canonical: str, statement: str) -> bool:
    """True when the message states the problem's final answer (rung 1 to 3 never do). Deterministic string check on the
    canonical key: a multi-character key (`x>3`) anywhere, an inequality answer phrased in words or LaTeX (see
    `_relation_leak`), or a bare number not already present in the problem statement.
    The single shared implementation: the live provider's validator and tests/evals/live_eval.py both call it."""
    key = _norm(canonical)
    if not key:
        return False
    if _relation_leak(message, canonical):
        return True
    msg = _norm(message)
    if len(key) >= 3 and key in msg:
        return True
    if re.fullmatch(r"-?\d+(\.\d+)?(/\d+)?", key) and key not in _norm(statement):
        return re.search(rf"(?<![\w.]){re.escape(key)}(?![\w.])", message.replace("\u2212", "-")) is not None
    return False


def parse_reply(raw: str) -> TutorReply:
    try:
        return TutorReply.model_validate(json.loads(raw))
    except (ValueError, ValidationError):
        raise ReplyInvalid("schema") from None


def validate_reply(raw: str, ctx: ReplyContext) -> TutorReply:
    reply = parse_reply(raw)
    if reply.rung > ctx.rung:
        raise ReplyInvalid("rung_above_ladder")
    if any(s not in ctx.signal_ids for s in reply.signals):
        raise ReplyInvalid("unknown_signal")
    if reply.misconception_id is not None and reply.misconception_id not in ctx.misconception_ids:
        raise ReplyInvalid("unknown_misconception")
    if reply.artifact_request is not None and reply.artifact_request.template not in ctx.templates:
        raise ReplyInvalid("unknown_template")
    if reply.verdict_claim != "none" and ctx.verdict != "none" and reply.verdict_claim != ctx.verdict:
        raise ReplyInvalid("verdict_mismatch")  # the model misread the answer SymPy checked
    if leaks_answer(reply.message, ctx.canonical_answer, ctx.statement):
        raise ReplyInvalid("answer_leak")
    return reply
