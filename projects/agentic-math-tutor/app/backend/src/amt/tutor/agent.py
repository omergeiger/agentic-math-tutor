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

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from amt.curriculum.loader import Curriculum
from amt.telemetry import get_telemetry
from amt.tutor.autofill import reply_for
from amt.tutor.events import make_event, record
from amt.tutor.mastery import CHECK, MAIN, counted_closed_problems
from amt.tutor.results import check_results, is_non_final, is_wrong
from amt.tutor.script import ScenarioBook, Step
from amt.tutor.signals import SignalEngine, SignalRules, TurnResult
from amt.tutor.state import LADDER, WORKED_EXAMPLE, TutorState
from amt.tutor.thresholds import clamp_threshold, default_threshold, preferred_threshold

SUCCESS_OUTCOMES = frozenset({"solved_alone", "solved_guided"})

# Logged trigger ids for transitions the engine makes itself (ladder doc section 3 and 4).
DE_ESCALATION_SIGNAL = "unaided_correct_step"
FULL_SOLUTION_SIGNAL = "full_solution_shown"
CHECK_WRONG_FIRST_SIGNAL = (
    "check_wrong_first_answer"  # v0.7 (D-S3-03): exit 3 -> 1 on a wrong first check answer
)
CHECK_EXIT_SIGNALS = (
    "help_request",
    "negative_reply",
)  # a signal on the check before any answer keeps its own id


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
        self._engines: dict[str, SignalEngine] = {}
        self.engine("")  # a bad cue list fails at startup, not in front of a student

    def engine(self, track: str) -> SignalEngine:
        """The student-text signal engine for a track (cues and limits from ladder-config, loaded once)."""
        if track not in self._engines:
            rules = SignalRules(self._cur.ladder, track)
            self._engines[track] = SignalEngine(rules, self._allow)
        return self._engines[track]

    def read_turn(self, state: TutorState, text: str, expected: tuple[str, ...] = ()) -> TurnResult:
        """Classify one typed turn (section 10), update counters, log signal events. The text is discarded here."""
        return self.engine(state.track).on_text(state, text, expected)

    def observe(
        self, state: TutorState, text: str, idle: bool, expected: tuple[str, ...] = ()
    ) -> TurnResult | None:
        """Signals for a live (unscripted) session turn; the text is classified and discarded. A scripted persona session
        never comes here: its signal events are in the script, so the engine would log them twice.
        With no expected answer a bare answer cannot be marked wrong, so it is not counted (only help or negative replies are)."""
        eng = self.engine(state.track)
        if idle:  # the client sends the check-in after its own threshold; it reports no timestamp
            eng.on_idle(state, eng.long_pause_s)
            return None
        if not expected and eng.classify(text)[0] == "answer_attempt":
            eng.end_pause(state)
            return TurnResult("answer_attempt", None, False)
        return eng.on_text(state, text, expected)

    def knows(self, persona_id: str) -> bool:
        return self._book.has(persona_id)

    def script_over(self, state: TutorState, persona_id: str) -> bool:
        """True when the persona's script has no further step to serve (the demo conversation is complete)."""
        return self._book.step(persona_id, state.cursor, "en") is None

    def next_reply(self, state: TutorState, persona_id: str, lang: str) -> dict[str, Any] | None:
        """O13: the student reply the script expects next (text and mistake flag), or None once the script is over. Read-only:
        it moves no cursor and logs nothing; an idle check-in step is skipped exactly as `respond` skips it."""
        cursor = state.cursor
        step = self._book.step(persona_id, cursor, lang)
        while step is not None and step.trigger == "idle":
            cursor += 1
            step = self._book.step(persona_id, cursor, lang)
        return None if step is None else reply_for(self._cur, persona_id, cursor, lang)

    def open(self, state: TutorState, persona_id: str, grade: int, track: str, lang: str) -> str:
        """Start the persona's session: log problem_started and return the opening problem text."""
        state.grade, state.track = grade, track
        self._start_problem(state, persona_id, {}, first=True)
        return self._book.opening(persona_id, lang)

    def mastery_closed(self, state: TutorState) -> list[dict[str, str]]:
        """Closed problems that count for mastery under the configured roles (a check-role follow-up never does)."""
        return counted_closed_problems(state, self._cur.counted_problem_roles)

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

    def _start_problem(
        self, state: TutorState, persona_id: str, scripted: dict[str, object], first: bool
    ) -> None:
        """Log problem_started. The first one comes from open(); a scripted one after a close is a new problem (D-S2-02)."""
        if state.problem_open:
            return  # already logged for this problem (the persona file repeats it at turn 1)
        if not first:
            state.problem_seq += 1
        state.problem_open = True
        fields = {k: v for k, v in scripted.items() if k != "event"}
        fields.update(
            skill_id=self._book.skill_id(persona_id),
            grade=state.grade,
            track=state.track,
            problem_seq=state.problem_seq,
        )
        record(state.events, make_event(self._allow, "problem_started", fields))

    def _apply(self, state: TutorState, persona_id: str, step: Step) -> None:
        # normalize first: an unknown word raises before any state is touched (D-S7-02)
        check_results(step.expect)
        names = {e["event"] for e in step.expect}
        was_after_solution = state.after_solution
        old = 3 if was_after_solution else state.rung  # after a full solution the log is already at 3 (3b)
        # A non-final check outcome (partial/none) at rung 3 keeps the post-solution state; the first correct or incorrect
        # answer, or a signal exit, decides the exit (6b, D-S6-01).
        keeps_state = was_after_solution and step.rung_after == 3 and self._non_final_check(step)
        state.after_solution = keeps_state
        new_problem = {"problem_started", "problem_closed"} <= names  # a close then a start: a boundary
        for e in step.expect:
            if e["event"] == "problem_started":
                self._start_problem(state, persona_id, e, first=False)
                continue
            if e["event"] == "followup_result":
                state.followup_pending = is_wrong(e.get("result"))
            if e["event"] == "problem_closed":
                e = self._close_problem(state, e)
            if e["event"] == "threshold_adjusted":
                e = self.adjust_threshold(state, e, preference=self._preference_in(step))
            record(state.events, e)
        # Every problem starts at rung 1; the boundary is problem_started only, never a 2 -> 1 de-escalation.
        # Return from a stepping stone (3a, not the state after a full solution) to the stopped guided step is not a
        # rung_transition (ladder doc section 6a log convention; stepping_stone.outcome records it, D-S5-01).
        stone_return = old == 3 and not was_after_solution and step.rung_after == 2
        if step.rung_after != old and "rung_transition" not in names and not new_problem and not stone_return:
            triggers = list(step.trigger_signal_ids)
            if not triggers and step.rung_after < old:
                # de-escalation: the student's unaided correct step, or for the exit from state 3 (D-S3-03) exactly one of
                # check_wrong_first_answer / the help_request or negative_reply that came before any answer.
                triggers = [
                    self._exit_trigger(step) if old == 3 and was_after_solution else DE_ESCALATION_SIGNAL
                ]
            self._transition(state, old, step.rung_after, triggers)
        state.rung = step.rung_after
        if step.rung_after == 4:
            # protocol: 4 -> 3 always, immediately; the check (3b) then starts at rung 1 when the student answers it.
            # A script that already carries the 4 -> 3 (full_solution_shown) is not logged twice.
            if not self._logged(step, 4, 3):
                self._transition(state, 4, 3, [FULL_SOLUTION_SIGNAL])
            state.after_solution = True
        if "worked_example" in step.tags:
            self.enter_worked_example(state)
        if "mode_return" in step.tags:
            state.mode = LADDER
            state.returned_at = len(state.closed_problems)
        self._log_artifacts(state, persona_id, step)
        kinds = [m.kind for m in step.messages]
        state.check_pending = kinds[-1:] == ["check_question"]  # D9 3b: the next turn answers it

    # ---- D-G44-07: threshold adjustments derived from state, and the one restart after a return ------------------------
    @staticmethod
    def _preference_in(step: Step) -> str | None:
        return next(
            (str(e.get("preference_type")) for e in step.expect if e["event"] == "preference_stated"), None
        )

    def threshold(self, state: TutorState, parameter: str) -> int:
        """The threshold now in force: the session override if any, else the ladder-config default for the track."""
        if parameter in state.thresholds:
            return state.thresholds[parameter]
        return default_threshold(self._cur.ladder, state.track, parameter)

    def adjust_threshold(
        self, state: TutorState, event: Mapping[str, Any], preference: str | None = None
    ) -> dict[str, Any]:
        """A `threshold_adjusted` event with `old` read from the session state and `new` from the stated preference
        (ladder-config `stated_preferences`), clamped to `ranges`. A scripted `old`/`new` is only a fallback for `new`."""
        ladder = self._cur.ladder
        param = str(event.get("parameter"))
        new = preferred_threshold(ladder, preference, param)
        if new is None:
            new = event.get("new")
        if not isinstance(new, int) or isinstance(new, bool):
            raise ValueError("threshold_adjusted needs an integer new value")
        new = clamp_threshold(ladder, param, new)
        out = {**event, "old": self.threshold(state, param), "new": new}
        state.thresholds[param] = new
        return out

    def worked_example_allowed(self, state: TutorState) -> bool:
        """Worked-example mode may start when it never returned, or once more after a return when a main problem was solved
        since (ladder doc: explicit restatement after a later success; return_scope rest_of_session otherwise)."""
        if state.returned_at is None:
            return True
        if state.restart_used:
            return False
        later = state.closed_problems[state.returned_at :]
        return any(p["role"] == MAIN and p["outcome"] in SUCCESS_OUTCOMES for p in later)

    def enter_worked_example(self, state: TutorState) -> bool:
        """Start (or restart) worked-example mode on an explicit statement. False and no change when a restart is not
        allowed; the caller then treats the turn as an ordinary ladder turn."""
        if not self.worked_example_allowed(state):
            return False
        if state.returned_at is not None:
            state.restart_used = True
            state.returned_at = None
        state.mode = WORKED_EXAMPLE
        return True

    @staticmethod
    def _exit_trigger(step: Step) -> str:
        """Trigger id of the 3 -> 1 exit after a full solution (ladder doc section 6a, v0.5). Exclusive: a signal on the check
        before any answer wins, then a wrong first answer, otherwise the unaided correct step. Ids only, no content."""
        for sid in CHECK_EXIT_SIGNALS:
            if any(e["event"] == "signal" and e.get("signal_id") == sid for e in step.expect):
                return sid
        if any(e["event"] == "check_question" and is_wrong(e.get("result")) for e in step.expect):
            return CHECK_WRONG_FIRST_SIGNAL
        return DE_ESCALATION_SIGNAL

    @staticmethod
    def _non_final_check(step: Step) -> bool:
        """True when the step's check outcome is partial/none and no student signal leaves state 3 in the same step."""
        checks = [e for e in step.expect if e["event"] == "check_question"]
        left = any(e["event"] == "signal" and e.get("signal_id") in CHECK_EXIT_SIGNALS for e in step.expect)
        return bool(checks) and not left and all(is_non_final(e.get("result")) for e in checks)

    @staticmethod
    def _logged(step: Step, old: int, new: int) -> bool:
        return any(
            e["event"] == "rung_transition" and e.get("from") == old and e.get("to") == new
            for e in step.expect
        )

    def _transition(self, state: TutorState, old: int, new: int, triggers: list[str]) -> None:
        get_telemetry().ladder_transition(old, new)
        record(
            state.events,
            make_event(
                self._allow,
                "rung_transition",
                {"from": old, "to": new, "trigger_signal_ids": triggers},
                self._cur.transition_reasons,
            ),
        )

    def _close_problem(self, state: TutorState, event: dict[str, object]) -> dict[str, object]:
        """Close the open problem and return the event with its role. One closed while a D4 follow-up is failing is the
        follow-up (a check), not a main problem; the engine's role wins over the script's (a mismatch is a script bug)."""
        role = CHECK if state.followup_pending else MAIN
        state.followup_pending = False
        state.problem_open = False
        state.closed_problems.append({"outcome": str(event.get("outcome")), "role": role})
        return {**event, "role": role}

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
