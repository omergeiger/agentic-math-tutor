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


def leaks_answer(message: str, canonical: str, statement: str) -> bool:
    """True when the message states the problem's final answer (rung 1 to 3 never do). Deterministic string check on the
    canonical key: a multi-character key (`x>3`) anywhere, or a bare number not already present in the problem statement."""
    key, msg = _norm(canonical), _norm(message)
    if not key:
        return False
    if len(key) >= 3 and key in msg:
        return True
    if re.fullmatch(r"-?\d+(\.\d+)?(/\d+)?", key) and key not in _norm(statement):
        return re.search(rf"(?<![\w.]){re.escape(key)}(?![\w.])", message.replace("−", "-")) is not None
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
