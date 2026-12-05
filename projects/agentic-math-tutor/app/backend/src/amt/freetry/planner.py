"""Free-try planner (docs/pedagogy/free-try-matcher.md sections 6 and 7): turns a RouteResult into one move on the MOCK provider.

What it never does: start below rung 1 or above rung 1 for a new problem, enter worked-example mode on its own, print a hint, a
step or an answer for typed text (AC-14.4), or call a model. Every reply is a string-table key plus a skill name and a bank
statement; the typed text is never echoed. D4 and D9 win: a request made while a problem is open is queued until the problem and
its check close (the ladder has no abandon outcome, O-2).

Session memory only (minors-privacy 1, 2): the state holds problem refs and counters, never typed text, math spans or cues.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from amt.curriculum.loader import Curriculum
from amt.freetry.data import MAIN, FreeTryData, Item
from amt.freetry.matcher import (
    ANSWER_ATTEMPT,
    EMPTY,
    FALLBACK,
    FREE_REQUEST,
    HELP_REQUEST,
    MATCHED,
    NEGATIVE_REPLY,
    NOT_FOR_GRADE,
    OFFER_SELECTION,
    OTHER,
    OUT_OF_SUBSET,
    QUEUED,
    SCOPE_LIMIT,
    STATED_PREFERENCE,
    Ctx,
    Matcher,
    OpenProblem,
    RouteResult,
)
from amt.privacy.logging_filter import log_event
from amt.tutor.agent import TutorAgent
from amt.tutor.checker import check_answer
from amt.tutor.events import make_event, record
from amt.tutor.signals import HELP_REQUEST as SIG_HELP
from amt.tutor.signals import NEGATIVE_REPLY as SIG_NEG
from amt.tutor.state import TutorState

CHECK_ROLE = "check"
MAX_CHECK_ATTEMPTS_KEY = "max_attempts_per_problem"


@dataclass
class OpenState:
    """The open free-try problem. Refs and counters only."""

    ref: str
    role: str  # main | check
    main_ref: str  # the main problem a check belongs to (equals ref for a main problem)
    socratic_exchanges: int = 0
    attempt: int = 1  # check attempt number
    aided: bool = False  # a help_request or negative_reply was seen on this problem


@dataclass
class FreeTryState:
    open: OpenState | None = None
    pending_offer: list[str] = field(default_factory=list)
    queued: str | None = None
    used_ids: list[str] = field(default_factory=list)
    opened: int = 0
    asked_example: bool = False


@dataclass(frozen=True)
class Msg:
    """One tutor bubble: a string-table key, its parameters, an optional bank statement and an optional offer list."""

    key: (
        str | None
    )  # None: the bubble is the bank statement alone (the check question; the divider is its only cue)
    params: dict[str, str] = field(default_factory=dict)
    problem: str | None = None
    offer: tuple[dict[str, Any], ...] = ()
    divider: bool = False

    def to_json(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "params": self.params,
            "problem": self.problem,
            "offer": list(self.offer),
            "divider": self.divider,
        }


def _need(op: OpenState | None) -> OpenState:
    if op is None:
        raise RuntimeError(
            "no open free-try problem"
        )  # a planner bug: the caller turns it into the visible fallback
    return op


class FreeTry:
    def __init__(self, cur: Curriculum, data: FreeTryData, agent: TutorAgent) -> None:
        self._cur, self._d, self._agent = cur, data, agent
        self.matcher = Matcher(data, cur.ladder)
        self._allow = cur.event_allow_list
        self._max_check = int(cur.ladder["easier_question"]["check_after_success"][MAX_CHECK_ATTEMPTS_KEY])

    # ---- entry points -----------------------------------------------------------------------------------------------
    def start(self, tutor: TutorState, free: FreeTryState, grade: int, track: str, lang: str) -> list[Msg]:
        """Session start is the LOBBY (spec O-10): welcome plus an offer, no scripted opening step."""
        tutor.grade, tutor.track = grade, track
        ctx = Ctx(lang, grade, track)
        return [Msg("freeTryWelcome"), *self._offer(tutor, free, ctx, "freeTryOfferIntro")]

    def turn(self, tutor: TutorState, free: FreeTryState, text: str, lang: str) -> list[Msg]:
        self._agent.engine(tutor.track).end_pause(
            tutor
        )  # a sent message resets long_pause (resets_on: message_sent)
        ctx = self._ctx(tutor, free, lang)
        try:
            res = self.matcher.route(text, ctx)
        except Exception:  # noqa: BLE001 - a matcher bug must never reach the student (section 7)
            res = RouteResult(OTHER, FALLBACK, "matcher_error")
            log_event("matcher_error")
        try:
            return self._plan(tutor, free, text, ctx, res)
        except Exception:  # noqa: BLE001 - the same visible fallback; no exception text anywhere
            log_event("planner_error")
            free.pending_offer = []
            return self._fallback(tutor, free, ctx, RouteResult(OTHER, FALLBACK, "matcher_error"))

    # ---- read-only helpers for the live tutor (no state change) ------------------------------------------------------
    def open_item(self, free: FreeTryState) -> Item | None:
        return None if free.open is None else self._d.by_ref[free.open.ref]

    def verdict(self, free: FreeTryState, text: str) -> str:
        """`correct`, `incorrect` or `none` (not an answer) for the open problem, decided by the checker (SymPy), never a model."""
        item = self.open_item(free)
        if item is None:
            return "none"
        atype = str(item.answer.get("type", ""))
        given = self.matcher.parse_answer(self._d.normalize(text)[0], atype)
        if not given:
            return "none"
        return "correct" if check_answer(atype, str(item.answer.get("canonical", "")), given) else "incorrect"

    # ---- planning ---------------------------------------------------------------------------------------------------
    def _ctx(self, tutor: TutorState, free: FreeTryState, lang: str) -> Ctx:
        op = None
        if free.open is not None:
            it = self._d.by_ref[free.open.ref]
            op = OpenProblem(it.ref, free.open.role, it.spans, str(it.answer.get("type", "")))
        return Ctx(lang, tutor.grade, tutor.track, op, tuple(free.pending_offer), frozenset(free.used_ids))

    def _plan(
        self, tutor: TutorState, free: FreeTryState, text: str, ctx: Ctx, res: RouteResult
    ) -> list[Msg]:
        if res.cls in (ANSWER_ATTEMPT, STATED_PREFERENCE, HELP_REQUEST, NEGATIVE_REPLY) or (
            res.cls == OTHER and free.open is not None
        ):
            return self._ladder(tutor, free, text, ctx, res)
        if res.cls == OFFER_SELECTION or (res.cls == FREE_REQUEST and res.route == MATCHED):
            if res.item_ref is None:
                raise RuntimeError("matched route without an item")
            self._record_event(tutor, res, 0)
            return self._open(tutor, free, self._d.by_ref[res.item_ref], ctx)
        if free.open is not None:
            self._record_event(tutor, res, 0)
            return self._while_open(tutor, free, ctx, res)
        if res.route in (SCOPE_LIMIT, OUT_OF_SUBSET, NOT_FOR_GRADE):
            key = {
                SCOPE_LIMIT: "freeTryLaterTopic",
                OUT_OF_SUBSET: "freeTryOutsideDemo",
                NOT_FOR_GRADE: "freeTryNotThisGrade",
            }[res.route]
            return self._offer(tutor, free, ctx, "freeTryOfferIntro", lead=key, logged=res)
        return self._fallback(tutor, free, ctx, res)

    def _fallback(self, tutor: TutorState, free: FreeTryState, ctx: Ctx, res: RouteResult) -> list[Msg]:
        lead = None if res.cls == EMPTY else "freeInputNeedsLiveModel"
        return self._offer(tutor, free, ctx, "freeTryOfferIntro", lead=lead, logged=res)

    def _while_open(self, tutor: TutorState, free: FreeTryState, ctx: Ctx, res: RouteResult) -> list[Msg]:
        """PROBLEM_OPEN and the matcher was consulted: queue a match, or answer and return to the problem (section 6)."""
        _need(free.open)
        if res.route == QUEUED:
            free.queued = res.item_ref  # one slot: a later matched request overwrites it
            return [Msg("freeTryFinishCurrentFirst")]
        key = {
            SCOPE_LIMIT: "freeTryLaterTopic",
            OUT_OF_SUBSET: "freeTryOutsideDemo",
            NOT_FOR_GRADE: "freeTryNotThisGrade",
        }.get(res.route or "", "freeInputNeedsLiveModel")
        if res.cls == EMPTY:
            return [self._back(tutor, free, ctx)]
        return [Msg(key), self._back(tutor, free, ctx)]

    def _back(self, tutor: TutorState, free: FreeTryState, ctx: Ctx) -> Msg:
        return Msg("freeTryBackToProblem", problem=self._statement(_need(free.open).ref, ctx.lang))

    # ---- offers and problem opening ---------------------------------------------------------------------------------
    def _offer(
        self,
        tutor: TutorState,
        free: FreeTryState,
        ctx: Ctx,
        intro: str | None,
        lead: str | None = None,
        logged: RouteResult | None = None,
    ) -> list[Msg]:
        items = self.matcher.offer(ctx)
        free.pending_offer = [i.ref for i in items]
        if logged is not None:
            self._record_event(tutor, logged, len(items))
        rows = tuple(
            {
                "n": n,
                "skill": self._d.skill_name(i.skill_id, ctx.lang),
                "problem": self._statement(i.ref, ctx.lang),
            }
            for n, i in enumerate(items, start=1)
        )
        # a lead key that already ends with the offer introduction ("Here are problems ...:") carries the list itself
        carries_list = lead in ("freeTryOutsideDemo", "freeTryNotThisGrade")
        out: list[Msg] = []
        if lead is not None:
            out.append(Msg(lead, offer=rows if carries_list else ()))
        if rows and not carries_list and intro is not None:
            out.append(Msg(intro, offer=rows))
        return out

    def _statement(self, ref: str, lang: str) -> str:
        item = self._d.by_ref[ref]
        return self._cur.item_statement(ref, lang, item.persona_id)

    def _open(self, tutor: TutorState, free: FreeTryState, item: Item, ctx: Ctx) -> list[Msg]:
        """Open a main problem at rung 1 with counters at 0 (a help cue in the request is NOT a signal, R-3)."""
        free.opened += 1
        free.pending_offer = []
        free.used_ids.append(item.ref)
        free.open = OpenState(item.ref, MAIN, item.ref)
        tutor.problem_seq = free.opened
        tutor.problem_open, tutor.rung, tutor.after_solution = True, 1, False
        tutor.check_pending = False
        self._agent.engine(tutor.track).new_problem(tutor)
        record(
            tutor.events,
            make_event(
                self._allow,
                "problem_started",
                {
                    "skill_id": item.skill_id,
                    "grade": tutor.grade,
                    "track": tutor.track,
                    "problem_seq": free.opened,
                },
            ),
        )
        return [
            Msg(
                "freeTryMatchedIntro",
                {"skill_name": self._d.skill_name(item.skill_id, ctx.lang)},
                problem=self._statement(item.ref, ctx.lang),
            ),
            Msg("freeTryAskFirst"),
        ]

    # ---- the ladder side: answers, signals, checks ------------------------------------------------------------------
    def _ladder(
        self, tutor: TutorState, free: FreeTryState, text: str, ctx: Ctx, res: RouteResult
    ) -> list[Msg]:
        op = _need(free.open)  # the matcher only returns these classes with a problem open
        eng = self._agent.engine(tutor.track)
        if res.cls == STATED_PREFERENCE:
            return self._preference(tutor, free, ctx, res)
        if res.cls == ANSWER_ATTEMPT:
            return self._answer(tutor, free, text, ctx)
        if res.cls in (HELP_REQUEST, NEGATIVE_REPLY):
            op.aided = True
            eng.on_class(tutor, SIG_HELP if res.cls == HELP_REQUEST else SIG_NEG)
        else:
            eng.end_pause(tutor)  # `other`: the tutor answers it as content, no signal
        return self._nudge(tutor, free, eng)

    def _nudge(self, tutor: TutorState, free: FreeTryState, eng: Any) -> list[Msg]:
        """Rung 1 stays a smaller question (never rung 4); 1 -> 2 only on the ladder entry conditions (section 3)."""
        op = _need(free.open)
        if tutor.rung == 1:
            triggers = eng.to_rung_2_triggers(tutor, op.socratic_exchanges)
            if triggers:
                record(
                    tutor.events,
                    make_event(
                        self._allow,
                        "rung_transition",
                        {"from": 1, "to": 2, "trigger_signal_ids": triggers},
                        self._cur.transition_reasons,
                    ),
                )
                tutor.rung = 2
                eng.new_step(tutor)
            else:
                op.socratic_exchanges += 1
        return [Msg("freeTryNudgeRung1" if tutor.rung == 1 else "freeTryNudgeRung2")]

    def _preference(self, tutor: TutorState, free: FreeTryState, ctx: Ctx, res: RouteResult) -> list[Msg]:
        """D4: only an explicit statement starts worked-example mode; `show me how` asks once (ask_once_if_unsure)."""
        if res.ambiguous_example:
            if free.asked_example:
                return self._nudge(tutor, free, self._agent.engine(tutor.track))
            free.asked_example = True
            return [Msg("freeTryAskExample")]
        if not self._agent.enter_worked_example(
            tutor
        ):  # returned to the ladder: one restart after a later success only
            return self._nudge(tutor, free, self._agent.engine(tutor.track))
        record(
            tutor.events, make_event(self._allow, "preference_stated", {"preference_type": "worked_examples"})
        )
        record(tutor.events, make_event(self._allow, "mode_switch", {"worked_example_on": True}))
        return [Msg("freeTryExampleLater"), self._back(tutor, free, ctx)]

    def _answer(self, tutor: TutorState, free: FreeTryState, text: str, ctx: Ctx) -> list[Msg]:
        op = _need(free.open)
        item = self._d.by_ref[op.ref]
        norm, _ = self._d.normalize(text)
        atype = str(item.answer.get("type", ""))
        given = self.matcher.parse_answer(norm, atype) or ""
        correct = check_answer(atype, str(item.answer.get("canonical", "")), given)
        eng = self._agent.engine(tutor.track)
        aided_before = tutor.signals.aided_on_step or op.aided
        eng.on_artifact_answer(
            tutor, correct
        )  # same counters and `signal` events as a typed answer (checker marks, not the LLM)
        if not correct:
            return self._after_wrong(tutor, free, ctx, eng)
        if op.role == MAIN:
            return self._main_solved(tutor, free, ctx, item, aided_before)
        return self._check_result(tutor, free, ctx, item, True)

    def _after_wrong(self, tutor: TutorState, free: FreeTryState, ctx: Ctx, eng: Any) -> list[Msg]:
        op = _need(free.open)
        if op.role == CHECK_ROLE:
            return self._check_result(tutor, free, ctx, self._d.by_ref[op.ref], False)
        return self._nudge(tutor, free, eng)

    def _main_solved(
        self, tutor: TutorState, free: FreeTryState, ctx: Ctx, item: Item, aided: bool
    ) -> list[Msg]:
        outcome = "solved_alone" if tutor.rung == 1 and not aided else "solved_guided"
        record(
            tutor.events,
            make_event(
                self._allow, "problem_closed", {"outcome": outcome, "skill_not_secured": False, "role": MAIN}
            ),
        )
        tutor.closed_problems.append({"outcome": outcome, "role": MAIN})
        tutor.problem_open = False
        check = self._pick_check(tutor, free, item, ctx)
        if check is None:  # no unused check item: the cycle closes (pool_exhausted_before_max_attempts)
            return self._close_cycle(tutor, free, ctx, "freeTryCorrect")
        return [Msg("freeTryCorrect"), *self._pose_check(tutor, free, ctx, item, check, 1)]

    def _check_result(
        self, tutor: TutorState, free: FreeTryState, ctx: Ctx, item: Item, ok: bool
    ) -> list[Msg]:
        op = _need(free.open)
        main = self._d.by_ref[op.main_ref]
        level = "easier" if (item.difficulty or 0) < (main.difficulty or 0) else "equal"
        record(
            tutor.events,
            make_event(
                self._allow,
                "check_question",
                {"result": "correct" if ok else "incorrect", "attempt_number": op.attempt, "level": level},
            ),
        )
        if ok:
            return self._close_cycle(tutor, free, ctx, "freeTryCorrect")
        nxt = self._pick_check(tutor, free, main, ctx) if op.attempt < self._max_check else None
        if nxt is None:  # attempts used up (on_exhausted: move on)
            return self._close_cycle(tutor, free, ctx, "freeTryCheckDone")
        return [Msg("freeTryCheckRetry"), *self._pose_check(tutor, free, ctx, main, nxt, op.attempt + 1)]

    def _pick_check(self, tutor: TutorState, free: FreeTryState, main: Item, ctx: Ctx) -> Item | None:
        """check_question_selection: the first unused pool item, track-preferred (bank), or the persona's check items (inline)."""
        if main.persona_id is None:
            pool = [self._d.by_ref[r] for r in main.check_pool if r in self._d.by_ref]
        else:
            pool = [i for i in self._d.items if i.persona_id == main.persona_id and i.role == CHECK_ROLE]
        unused = [i for i in pool if i.ref not in free.used_ids]
        preferred = [i for i in unused if i.tracks is None or tutor.track in i.tracks]
        chosen = preferred or unused
        return chosen[0] if chosen else None

    def _pose_check(
        self, tutor: TutorState, free: FreeTryState, ctx: Ctx, main: Item, check: Item, attempt: int
    ) -> list[Msg]:
        """The D9 check starts at rung 1 and is not re-routed through the matcher: its answers are answer_attempts."""
        free.used_ids.append(check.ref)
        free.open = OpenState(check.ref, CHECK_ROLE, main.ref, attempt=attempt)
        tutor.rung, tutor.after_solution, tutor.check_pending = 1, False, True
        eng = self._agent.engine(tutor.track)
        eng.new_step(tutor)
        return [Msg(None, problem=self._statement(check.ref, ctx.lang), divider=True)]

    def _close_cycle(self, tutor: TutorState, free: FreeTryState, ctx: Ctx, key: str) -> list[Msg]:
        """The problem and its check are closed: post the queued request (rung 1), else the offer again (LOBBY)."""
        free.open = None
        tutor.problem_open, tutor.check_pending, tutor.rung = False, False, 1
        out = [Msg(key)]
        lobby = Ctx(ctx.lang, ctx.grade, ctx.track, None, (), frozenset(free.used_ids))
        if free.queued is not None and free.queued in self._d.by_ref:
            ref, free.queued = free.queued, None
            return out + self._open(tutor, free, self._d.by_ref[ref], lobby)
        free.queued = None
        return out + self._offer(tutor, free, lobby, "freeTryOfferIntro")

    # ---- logging (section 9): coded fields only ---------------------------------------------------------------------
    def _record_event(self, tutor: TutorState, res: RouteResult, offer_size: int) -> None:
        record(
            tutor.events,
            make_event(
                self._allow,
                "free_input_routed",
                {
                    "route": res.route,
                    "reason_code": res.reason_code,
                    "match_kind": res.match_kind,
                    "skill_id": res.skill_id,
                    "topic_group": res.topic_group,
                    "score": res.score,
                    "tie_break_used": res.tie_break_used,
                    "help_cue_present": res.help_cue_present,
                    "track_relaxed": res.track_relaxed,
                    "offer_size": offer_size,
                },
            ),
        )
        log_event("free_input_routed", route=str(res.route), reason=str(res.reason_code))


__all__ = ["FreeTry", "FreeTryState", "Msg"]
