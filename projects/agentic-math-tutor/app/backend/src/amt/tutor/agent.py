"""Tutor agent for the scripted mock: serves a persona's scenario step by step and keeps the ladder state and event record.

What it does (loop-plugin:escalation-ladder, ADR-0002):
- chooses the scenario by the session's persona; the step for each student turn comes from data, never from student text
  (the mock provider does not see content, so `rung_after` and the coded events come from the persona file);
- streams a step's messages in order, each as its own bubble, with the C-9 divider before every check question (D9 3b, also the
  worked-example follow-up, D4);
- tracks rung, mode (ladder or worked example) and whether a check question is pending;
- records session-scoped events: names and coded fields from the ladder-config allow-list, no message content.

A live provider will replace the script lookup (`ScenarioBook.step`) with a model call plus the real signal detector; the state,
the divider rule and the event record stay.
"""

from __future__ import annotations

from dataclasses import dataclass

from amt.curriculum.loader import Curriculum
from amt.tutor.events import make_event, record
from amt.tutor.script import ScenarioBook, Step
from amt.tutor.state import LADDER, WORKED_EXAMPLE, TutorState


@dataclass(frozen=True)
class Outgoing:
    """One bubble to stream. `divider_before` asks the UI for the C-9 separator first. No rung or mode name is exposed."""

    kind: str
    text: str
    divider_before: bool
    artifact: dict[str, object] | None = None


class TutorAgent:
    def __init__(self, book: ScenarioBook, curriculum: Curriculum) -> None:
        self._book = book
        self._allow = curriculum.event_allow_list
        self._cur = curriculum

    def knows(self, persona_id: str) -> bool:
        return self._book.has(persona_id)

    def open(self, state: TutorState, persona_id: str, grade: int, track: str, lang: str) -> str:
        """Start the persona's session: log problem_started and return the opening problem text."""
        record(
            state.events,
            make_event(
                self._allow,
                "problem_started",
                {
                    "skill_id": self._book.skill_id(persona_id),
                    "grade": grade,
                    "track": track,
                    "problem_seq": state.problem_seq,
                },
            ),
        )
        return self._book.opening(persona_id, lang)

    def respond(
        self, state: TutorState, persona_id: str, lang: str, idle: bool = False
    ) -> list[Outgoing] | None:
        """Serve the next scripted turn. None means there is nothing to say (idle with no check-in due, or script over)."""
        cursor = state.cursor
        step = self._book.step(persona_id, cursor, lang)
        if idle:
            if step is None or step.trigger != "idle":
                return None  # an idle ping never advances the script unless a check-in is due
        else:
            while (
                step is not None and step.trigger == "idle"
            ):  # the student answered before the check-in: skip it
                cursor += 1
                step = self._book.step(persona_id, cursor, lang)
            if step is None:
                state.cursor = cursor
                return None
        state.cursor = step.after_turn + 1
        self._apply(state, persona_id, step)
        return [Outgoing(m.kind, m.text, m.divider_before, m.artifact) for m in step.messages]

    def _apply(self, state: TutorState, persona_id: str, step: Step) -> None:
        names = {e["event"] for e in step.expect}
        for e in step.expect:
            if e["event"] != "problem_started":  # logged once by open()
                record(state.events, e)
        old = state.rung
        if step.rung_after != old and "rung_transition" not in names:
            record(
                state.events,
                make_event(
                    self._allow,
                    "rung_transition",
                    {"from": old, "to": step.rung_after, "trigger_signal_ids": []},
                ),
            )
        state.rung = step.rung_after
        if "worked_example" in step.tags:
            state.mode = WORKED_EXAMPLE
        if "mode_return" in step.tags:
            state.mode = LADDER
        self._log_artifacts(state, persona_id, step)
        kinds = [m.kind for m in step.messages]
        state.check_pending = kinds[-1] == "check_question"  # D9 3b: the next turn answers it

    def _log_artifacts(self, state: TutorState, persona_id: str, step: Step) -> None:
        for m in step.messages:
            if m.artifact:
                record(
                    state.events,
                    make_event(
                        self._allow,
                        "artifact_shown",
                        {
                            "template_id": m.artifact["template"],
                            "skill_id": self._book.skill_id(persona_id),
                            "problem_seq": state.problem_seq,
                            "source": "problem" if "from_problem" in m.artifact else "inline",
                        },
                    ),
                )


__all__ = ["Outgoing", "TutorAgent"]
