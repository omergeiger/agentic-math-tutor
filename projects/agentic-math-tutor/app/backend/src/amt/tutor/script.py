"""Scenario scripts for the scripted mock (mock_replies.yaml `scenarios`): load, validate, resolve placeholders.

A scenario is one synthetic persona's session as data. Nothing here reads student text. Everything student-facing is resolved
from curriculum data: `{term:id}` from the glossary, `{item:id}` from the problem bank or the persona's inline items.
Validation happens once at load so a bad script fails at startup, never in front of a student.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from amt.curriculum.loader import Curriculum, CurriculumError
from amt.tutor.events import make_event

_TERM = re.compile(r"\{term:([a-z0-9-]+)\}")
_ITEM = re.compile(r"\{item:([A-Za-z0-9-]+)\}")
KINDS = {"tutor", "stepping_stone", "check_question"}
LANGS = ("he", "en")
SOLUTION_MODES = {"show_solution"}
# rung changes the ladder allows (ladder doc): 1 -> 2 only; 3 only from 2; 4 from 2 or 3; any step down is de-escalation.
_ALLOWED_UP = {(1, 2), (2, 3), (2, 4), (3, 4)}


class ScriptError(RuntimeError):
    """The scenario data violates the ladder, D9 or D4 rules. Raised at startup."""


@dataclass(frozen=True)
class Message:
    kind: str
    text: str
    artifact: dict[str, Any] | None = None

    @property
    def divider_before(self) -> bool:
        """C-9: a check question is preceded by the divider; the divider is the only cue (the text never says 'check')."""
        return self.kind == "check_question"


@dataclass(frozen=True)
class Step:
    after_turn: int
    trigger: str | None
    rung_after: int
    tags: tuple[str, ...]
    messages: tuple[Message, ...]
    expect: tuple[
        dict[str, Any], ...
    ]  # coded events the persona file expects after this turn, already validated


class ScenarioBook:
    def __init__(self, doc: dict[str, Any], curriculum: Curriculum) -> None:
        self._cur = curriculum
        self._raw: dict[str, dict[str, Any]] = {}
        for sc in doc.get("scenarios", []):
            self._raw[sc["persona_id"]] = sc
        self._steps: dict[str, dict[int, dict[str, Any]]] = {
            pid: {int(s["after_turn"]): s for s in sc["steps"]} for pid, sc in self._raw.items()
        }
        self._validate()

    # ---- lookup -----------------------------------------------------------------------------------------------------
    def persona_ids(self) -> list[str]:
        return sorted(self._raw)

    def has(self, persona_id: str) -> bool:
        return persona_id in self._raw

    def skill_id(self, persona_id: str) -> str:
        return str(self._raw[persona_id]["skill_id"])

    def opening(self, persona_id: str, lang: str) -> str:
        return self._cur.persona_opening(persona_id, lang)

    def step(self, persona_id: str, turn: int, lang: str) -> Step | None:
        raw = self._steps[persona_id].get(turn)
        return None if raw is None else self._build(persona_id, raw, lang)

    # ---- resolution -------------------------------------------------------------------------------------------------
    def _fill(self, template: str, lang: str, persona_id: str) -> str:
        out = _TERM.sub(lambda m: self._cur.term(m.group(1), lang), template)
        return _ITEM.sub(lambda m: self._cur.item_statement(m.group(1), lang, persona_id), out)

    def _build(self, persona_id: str, raw: dict[str, Any], lang: str) -> Step:
        msgs = tuple(
            Message(m["kind"], self._fill(str(m[lang]), lang, persona_id), m.get("artifact"))
            for m in raw["messages"]
        )
        return Step(
            after_turn=int(raw["after_turn"]),
            trigger=raw.get("trigger"),
            rung_after=int(raw["rung_after"]),
            tags=tuple(raw.get("tags", [])),
            messages=msgs,
            expect=tuple(self._expect(persona_id, int(raw["after_turn"]))),
        )

    def _expect(self, persona_id: str, turn: int) -> list[dict[str, Any]]:
        allow = self._cur.event_allow_list
        out: list[dict[str, Any]] = []
        for p in self._cur._personas_doc:  # noqa: SLF001 - same package family, read-only
            if p["id"] != persona_id:
                continue
            for t in p["scenario"]["turns"]:
                if int(t["seq"]) == turn:
                    for e in t.get("expect", []):
                        out.append(make_event(allow, e["event"], e.get("fields", {})))
        return out

    # ---- validation (D9 check-after-success, D4 worked example, ladder order, artifact policy) -------------------------
    def _validate(self) -> None:
        for pid, sc in self._raw.items():
            if pid not in self._cur.personas:
                raise ScriptError(f"scenario for unknown persona {pid}")
            rung = 1
            for turn in sorted(self._steps[pid]):
                raw = self._steps[pid][turn]
                where = f"{sc['id']} step {turn}"
                tags = set(raw.get("tags", []))
                kinds = [m["kind"] for m in raw["messages"]]
                if not kinds or any(k not in KINDS for k in kinds):
                    raise ScriptError(f"{where}: empty or unknown message kind")
                after = int(raw["rung_after"])
                if after not in (1, 2, 3, 4):
                    raise ScriptError(f"{where}: rung_after out of range")
                if after > rung and (rung, after) not in _ALLOWED_UP:
                    raise ScriptError(f"{where}: rung {rung} -> {after} skips the ladder")
                rung = after
                if "check_question" in kinds and kinds[-1] != "check_question":
                    raise ScriptError(f"{where}: the check question must be the last message")
                needs_check = "check_after_success" in tags or "worked_example" in tags or after == 4
                if needs_check and "check_question" not in kinds:
                    raise ScriptError(
                        f"{where}: D9 3b / D4 needs a check question after success or a full solution"
                    )
                if "stepping_stone" in kinds and after != 3:
                    raise ScriptError(f"{where}: a stepping stone belongs to rung 3")
                for m in raw["messages"]:
                    mode = (m.get("artifact") or {}).get("mode")
                    if mode in SOLUTION_MODES and after != 4 and "worked_example" not in tags:
                        raise ScriptError(f"{where}: solution-revealing artifact before rung 4")
            # every placeholder must resolve in both languages, and every expected event must be allow-listed
            for turn in self._steps[pid]:
                for lang in LANGS:
                    try:
                        self.step(pid, turn, lang)
                    except (CurriculumError, KeyError) as exc:
                        raise ScriptError(f"{sc['id']} step {turn} ({lang}): {exc}") from exc
