"""O13 demo autofill: the persona's next scripted student reply, for the presenter's read-only composer.

Pure data lookup in personas.yaml (turn `student.value`, `student.demo_reply` {he, en}, `utterance_*`). Nothing here reads student
text, logs, or records an event: the reply is shown, and when the presenter presses send it travels as an ordinary turn.
"""

from __future__ import annotations

import re
from typing import Any

from amt.curriculum.loader import Curriculum

_WRONG_NOTE = re.compile(r"\bwrong\b", re.I)
_WRONG_TRIGGERS = {"wrong_streak", "followup_fail"}


def reply_text(student: dict[str, Any], lang: str) -> str | None:
    """The text to type for a student turn: `demo_reply[lang]`, then the language's utterance, then the (math) value."""
    demo = student.get("demo_reply") or {}
    for cand in (demo.get(lang), student.get(f"utterance_{lang}"), student.get("value")):
        if isinstance(cand, str) and cand.strip():
            return cand
    return None


def is_mistake(turn: dict[str, Any]) -> bool:
    """A deliberate mistake: the turn names a misconception, its note marks it wrong, or the script logs a failure for it."""
    student = turn["student"]
    if student.get("mc_id") or _WRONG_NOTE.search(str(student.get("note", ""))):
        return True
    for e in turn.get("expect", []):
        f = e.get("fields") or {}
        if e.get("event") == "signal" and f.get("signal_id") == "wrong_streak":
            return True
        if e.get("event") == "followup_result" and f.get("result") == "fail":
            return True
        if e.get("event") == "rung_transition":
            ids = set(f.get("trigger_signal_ids") or []) | set(f.get("trigger_signal_ids_include") or [])
            if ids & _WRONG_TRIGGERS:
                return True
    return False


def reply_for(cur: Curriculum, persona_id: str, seq: int, lang: str) -> dict[str, Any] | None:
    """{"text", "mistake"} for the persona's student turn `seq`; `mistake` is {"name"} (misconception name, tooltip) or None."""
    found = cur.persona_turn(persona_id, seq)
    if found is None:
        return None
    persona, turn = found
    text = reply_text(turn["student"], lang)
    if text is None:
        return None
    mistake: dict[str, str] | None = None
    if is_mistake(turn):
        mc = cur.misconceptions.get(str(turn["student"].get("mc_id") or persona.get("primary_mc")), {})
        mistake = {"name": str(mc.get(f"name_{lang}") or mc.get("name_en") or "")}
    return {"text": text, "mistake": mistake}
