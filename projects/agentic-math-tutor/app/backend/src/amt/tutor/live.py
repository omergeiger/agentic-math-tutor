"""Live tutoring turn: the model writes the nudge, the engine decides everything else.

Who owns what (loop-plugin:escalation-ladder, D4, D9):
- the ladder state, signal counters, rung transitions, check questions and every correctness verdict stay in the deterministic
  free-try planner and the SymPy checker; they run BEFORE the model is asked and the model cannot change them;
- the model supplies only the wording of a rung 1 or rung 2 nudge, plus advisory fields (misconception id, artifact request)
  that are validated against curriculum data before they are used;
- the prompt is built from data: rules from data/live_strings.yaml, rung names from ladder-config, the misconception catalog,
  glossary terms and templates of the current skill from the curriculum. No Hebrew term or problem is hardcoded.
No student text is kept: it goes into the request and is dropped. Nothing here logs content.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from amt.curriculum.loader import Curriculum
from amt.freetry.data import FreeTryData, Item
from amt.llm.anthropic_provider import DONE, AnthropicProvider
from amt.llm.schema import ReplyContext, ReplyInvalid, TutorReply, validate_reply
from amt.tutor.events import make_event, record
from amt.tutor.state import TutorState

NUDGE_KEYS = frozenset({"freeTryNudgeRung1", "freeTryNudgeRung2"})  # the planner messages the model may word


def _escape_tag(text: str) -> str:
    """Neutralise angle brackets so student text can never close or open the <student_message> delimiter."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@dataclass(frozen=True)
class LiveResult:
    kind: str  # model | fallback | session_cap | global_cap
    reply: TutorReply | None = None
    notice: str = ""  # student-facing notice text (fallback and caps)
    tokens: int = 0
    cost_usd: float = 0.0
    code: str = ""  # fixed failure code


class LiveTutor:
    def __init__(
        self, provider: AnthropicProvider, cur: Curriculum, data: FreeTryData, strings_path: Path
    ) -> None:
        self._p, self._cur, self._d = provider, cur, data
        doc: dict[str, Any] = yaml.safe_load(strings_path.read_text(encoding="utf-8"))
        self._rules = [str(r) for r in doc["system_rules"]]
        self._notices: dict[str, dict[str, str]] = doc["notices"]
        self._signals: frozenset[str] = cur.transition_reasons.student_signals

    # ---- prompt ------------------------------------------------------------------------------------------------------
    def _skill_lines(self, item: Item, lang: str) -> tuple[list[str], frozenset[str], frozenset[str]]:
        skill = self._cur.skills[item.skill_id]
        mc_ids = [m for m, e in self._cur.misconceptions.items() if item.skill_id in e.get("skill_ids", [])]
        mcs = [
            f"- {m}: {self._cur.misconceptions[m].get('name_en')} / {self._cur.misconceptions[m].get('name_he')}"
            for m in mc_ids
        ]
        templates = [str(t) for t in skill.get("artifact_templates", [])]
        raw = self._cur.item(item.ref, item.persona_id)
        terms = [
            f"- {self._cur.term(str(t), 'he')} = {self._cur.term(str(t), 'en')}"
            for t in raw.get("glossary_terms", [])
            if str(t) in self._cur.terms
        ]
        lines = [
            f"SKILL: {self._d.skill_name(item.skill_id, lang)} ({item.skill_id})",
            "GLOSSARY (Hebrew = English):",
            *(terms or ["- none"]),
            "MISCONCEPTIONS (ids you may report):",
            *(mcs or ["- none"]),
            "ARTIFACTS (template ids you may request): " + (", ".join(templates) or "none"),
            "SIGNALS (ids you may report): " + ", ".join(sorted(self._signals)),
        ]
        return lines, frozenset(mc_ids), frozenset(templates)

    def build(
        self, item: Item, rung: int, verdict: str, text: str, lang: str
    ) -> tuple[str, str, ReplyContext]:
        lines, mc_ids, templates = self._skill_lines(item, lang)
        rung_name = next((r["name"] for r in self._cur.ladder["rungs"] if r["id"] == rung), str(rung))
        statement = self._cur.item_statement(item.ref, lang, item.persona_id)
        system = "\n".join([*self._rules, "", *lines])
        user = "\n".join(
            [
                f"LANGUAGE: {'Hebrew' if lang == 'he' else 'English'}",
                f"RUNG: {rung} ({rung_name})",
                f"VERDICT: {verdict}",
                f"PROBLEM: {statement}",
                f"<student_message>{_escape_tag(text)}</student_message>",
            ]
        )
        canonical = str(item.answer.get("canonical", ""))
        ctx = ReplyContext(rung, verdict, self._signals, mc_ids, templates, canonical, statement)
        return system, user, ctx

    # ---- one turn ----------------------------------------------------------------------------------------------------
    def notice(self, kind: str, lang: str) -> str:
        return self._notices[kind][lang if lang in ("he", "en") else "en"]

    async def nudge(
        self, session_key: str, item: Item, rung: int, verdict: str, text: str, lang: str
    ) -> LiveResult:
        system, user, ctx = self.build(item, rung, verdict, text, lang)
        done = await self._p.complete(session_key, system, user)
        if done.status == "session_cap":
            return LiveResult("session_cap", notice=self.notice("cap_session", lang))
        if done.status == "global_cap":
            return LiveResult("global_cap", notice=self.notice("cap_global", lang))
        if done.status != DONE:
            return LiveResult(
                "fallback",
                notice=self.notice("fallback", lang),
                tokens=done.tokens,
                cost_usd=done.cost_usd,
                code=done.error_code,
            )
        try:
            reply = validate_reply(done.text, ctx)
        except ReplyInvalid as exc:
            return LiveResult(
                "fallback",
                notice=self.notice("fallback", lang),
                tokens=done.tokens,
                cost_usd=done.cost_usd,
                code=exc.code,
            )
        return LiveResult("model", reply=reply, tokens=done.tokens, cost_usd=done.cost_usd)

    def record_misconception(self, state: TutorState, item: Item, reply: TutorReply) -> None:
        if reply.misconception_id:
            record(
                state.events,
                make_event(
                    self._cur.event_allow_list,
                    "misconception_detected",
                    {"mc_id": reply.misconception_id, "skill_id": item.skill_id},
                ),
            )

    def forget(self, session_key: str) -> None:
        self._p.guard.forget_session(session_key)
