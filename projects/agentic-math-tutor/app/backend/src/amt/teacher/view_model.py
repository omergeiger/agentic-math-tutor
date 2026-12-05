"""Teacher view model (ADR-0011, docs/pedagogy/teacher-view-spec.md): a pure function of the session's ordered event list, the
curriculum catalog and a few coded session attributes. No transcript, problem text, answer key, session id or clock reaches it.

The output is language-neutral apart from catalog names (skill, misconception, template), which are resolved for `lang`. Every
text is a message `Msg` the client renders from its string table:

    Msg = str                                  plain catalog text (a name)
        | {"s": key, "p": {name: Msg}}         string-table key with parameters
        | {"ltr": str}                         an ID or number, rendered in an LTR isolate
        | {"join": [Msg, ...], "sep": str}     parts joined with a separator

Rows come 1:1 from allow-listed events in order; an event with no row type, or a value with no string, yields no row (the view
invents nothing). Event order is the list order (there is no clock and no per-event sequence field).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from amt.artifacts import quick_quiz
from amt.tutor.mastery import MAIN, mastery_state
from amt.tutor.results import CORRECT, INCORRECT, NONE, PARTIAL, normalize_result

if TYPE_CHECKING:
    from amt.curriculum.loader import Curriculum

Msg = Any  # see the module docstring

ROW_LABELS = {
    "problem_start": "rowProblemStart",
    "misconception": "rowMisconception",
    "escalation": "rowEscalation",
    "de_escalation": "rowDeEscalation",
    "stepping_stone": "rowSteppingStone",
    "check_question": "rowCheck",
    "problem_closed": "rowProblemClosed",
    "threshold_adjustment": "rowThreshold",
    "preference": "rowPreference",
    "mode_switch": "rowModeSwitch",
    "example_shown": "rowExampleShown",
    "followup": "rowFollowup",
    "mode_return": "rowModeReturn",
    "artifact_interaction": "rowArtifact",
}
STUDENT_REASONS = frozenset({"wrong_streak", "long_pause", "negative_reply", "help_request"})
ENGINE_REASONS = frozenset(
    {"followup_fail", "unaided_correct_step", "full_solution_shown", "check_wrong_first_answer"}
)
OUTCOME_KEYS = {
    "solved_alone": "outcomeSolvedAlone",
    "solved_guided": "outcomeSolvedGuided",
    "shown_solution": "outcomeShownSolution",
}
# Stone outcome map (D-S11-02): `unresolved` is a stone posed but not solved when the ladder moved on to rung 4.
STONE_OUTCOME_KEYS = {**OUTCOME_KEYS, "unresolved": "outcomeUnresolved"}
# Check result map (D-S11-03), keyed by the canonical result (ladder doc 6b); `pass`/`fail` normalize to correct/incorrect.
CHECK_RESULT_KEYS = {
    CORRECT: "resultPass",
    INCORRECT: "resultFail",
    PARTIAL: "resultPartial",
    NONE: "resultNotFinished",
}
STONE_REASONS = frozenset({"step_failing", "prerequisite_gap", "low_confidence_pattern"})
PREFERENCE_KEYS = {
    "worked_examples": "workedExamplePreferenceRow",
    "try_alone": "prefRow_try_alone",
    "hints_sooner": "prefRow_hints_sooner",
}
LEVEL_KEYS = {"easier": "levelEasier", "equal": "levelEqual"}
MASTERY_KEYS = {
    "new": "masteryNew",
    "in_progress": "masteryInProgress",
    "not_secured": "masteryNotSecured",
    "struggling": "masteryStruggling",
    "mastered": "masteryMastered",
}
THRESHOLD_PARAMS = frozenset(
    {"wrong_streak", "long_pause_s", "min_guided_steps", "worked_example_return_fails"}
)
CAUSES = frozenset({"track", "stated_preference"})
ROLE_KEYS = {"check": "supportLevel_check", "stepping_stone": "supportLevel_easier"}
# Support-level name by logged rung; rung 3 depends on how it was entered (3a easier question, 3b check).
_RUNG_NAMES = {1: "supportLevel_socratic", 2: "supportLevel_guided", 4: "supportLevel_full"}


@dataclass(frozen=True)
class ViewContext:
    """Coded session attributes the view may show. `persona_id` is a synthetic script code; a free try has None."""

    persona_id: str | None
    grade: int
    track: str
    lang: str
    completed: bool


@dataclass(frozen=True)
class ViewCatalog:
    """Static curriculum data the view reads (names, source labels, thresholds, versions). No student data."""

    skills: Mapping[str, Mapping[str, Any]]
    misconceptions: Mapping[str, Mapping[str, Any]]
    mastery: Mapping[str, Any]
    label_map: Mapping[str, str]
    template_names: Mapping[str, Mapping[str, str]]
    min_guided_steps_by_track: Mapping[str, int]
    min_guided_steps_default: int
    artifact_row_cap: int
    curriculum_version: str
    ladder_version: str

    @classmethod
    def from_curriculum(cls, cur: Curriculum, template_names: Mapping[str, Mapping[str, str]]) -> ViewCatalog:
        ladder = cur.ladder
        cap = int(ladder["teacher_view_row_types"]["artifact_row_cap"]["max_artifact_rows_per_problem"])
        by_track = {
            t: int(v["min_guided_steps"])
            for t, v in (ladder.get("tracks") or {}).items()
            if v and "min_guided_steps" in v
        }
        return cls(
            skills=cur.skills,
            misconceptions=cur.misconceptions,
            mastery=ladder["mastery"],
            label_map=cur.artifact_label_map,
            template_names=template_names,
            min_guided_steps_by_track=by_track,
            min_guided_steps_default=int(ladder["default"]["min_guided_steps"]),
            artifact_row_cap=cap,
            curriculum_version=cur.version,
            ladder_version=cur.ladder_version,
        )


def s(key: str, **params: Msg) -> dict[str, Any]:
    return {"s": key, "p": params} if params else {"s": key}


def ltr(value: object) -> dict[str, str]:
    return {"ltr": str(value)}


def join(parts: Sequence[Msg], sep: str = ", ") -> dict[str, Any]:
    return {"join": list(parts), "sep": sep}


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def source_badge(source: object) -> str:
    """AC-10.9: the label follows the skill's own `source`; a spec-only or unverified skill never shows the MoE label."""
    text = str(source or "").strip()
    if text.startswith("MoE"):
        return "sourceMoe"
    if text.startswith("grade8-spec"):
        return "sourceSpec"
    return "sourceUnverified"


class _Walk:
    """One pass over the events, in order, keeping the small amount of state the rows need (all coded, no content)."""

    def __init__(
        self, events: Sequence[Mapping[str, Any]], ctx: ViewContext, cat: ViewCatalog, lang: str
    ) -> None:
        self.ctx, self.cat, self.lang = ctx, cat, lang
        self.rows: list[dict[str, Any]] = []
        self.skill: str | None = None
        self.problem_n: int | None = None
        self.counter: dict[str, int] = {}  # latest logged counter per student signal id
        self.rung3_from_stone = (
            False  # rung 3 entered from 2 is the easier question (3a), from 4 the check (3b)
        )
        self.thresholds: dict[str, int] = {}
        self.badge = False
        self.artifact_rows = 0
        self.overflow: dict[str, Any] | None = None
        self.order: list[str] = []  # skills in order of first problem_started
        self.grade_of: dict[str, int] = {}
        self.main_outcomes: dict[str, list[str]] = {}
        self.closes: dict[
            str, list[tuple[str, str, bool]]
        ] = {}  # per skill: (role, outcome, skill_not_secured)
        self.mcs: dict[str, int] = {}
        self.mc_skill: dict[str, str] = {}
        self.closed_any = False
        for e in events:
            self.handle(e)

    # -- helpers
    def add(self, kind: str, detail: Msg) -> dict[str, Any]:
        row = {"n": len(self.rows) + 1, "type": kind, "label": s(ROW_LABELS[kind]), "detail": detail}
        self.rows.append(row)
        return row

    def skill_name(self, skill_id: str | None) -> Msg:
        info = self.cat.skills.get(skill_id or "")
        if info is None:
            return ltr(skill_id or "")
        return str(info.get("he") if self.lang == "he" else info.get("en") or info.get("he"))

    def rung_name(self, rung: int, entering: bool, came_from: int) -> str | None:
        if rung == 3:
            stone = came_from == 2 if entering else self.rung3_from_stone
            return "supportLevel_easier" if stone else "supportLevel_check"
        return _RUNG_NAMES.get(rung)

    def min_guided(self) -> int:
        if "min_guided_steps" in self.thresholds:
            return self.thresholds["min_guided_steps"]
        return self.cat.min_guided_steps_by_track.get(self.ctx.track, self.cat.min_guided_steps_default)

    def reason(self, triggers: Sequence[str], frm: int, to: int) -> Msg | None:
        parts: list[Msg] = []
        for t in triggers:
            if t in STUDENT_REASONS:
                n = self.counter.get(t)
                if frm == 2 and to == 4 and t == "wrong_streak":
                    parts.append(s("reasonAfterGuidedSteps", k=ltr(self.min_guided())))
                elif t == "help_request" or n is None:
                    parts.append(s(f"reason_{t}"))
                else:
                    parts.append(s("reasonCounter", reason=s(f"reason_{t}"), n=ltr(n)))
            elif t in ENGINE_REASONS:
                parts.append(s(f"reason_{t}"))
        return join(parts) if parts else None

    def artifact(self, e: Mapping[str, Any]) -> None:
        names = self.cat.template_names.get(str(e.get("template_id")))
        if names is None:
            return
        name = names.get(self.lang) or names.get("en", "")
        row = quick_quiz.teacher_row(e, name, self.cat.label_map)
        if row is None:
            return
        self.artifact_rows += 1
        if self.artifact_rows <= self.cat.artifact_row_cap:
            self.add(
                "artifact_interaction",
                s("rowArtifactDetail", tool=name, result=s(f"artifactLabel_{row['result_label']}")),
            )
        elif self.overflow is None:  # the rest of this problem collapses into one counted row
            self.overflow = self.add("artifact_interaction", s("artifactRowCollapsed", tool=name, n=ltr(1)))
        else:
            self.overflow["detail"]["p"]["n"] = ltr(int(self.overflow["detail"]["p"]["n"]["ltr"]) + 1)

    # -- events
    def handle(self, e: Mapping[str, Any]) -> None:  # noqa: C901 - one dispatch over the allow-listed events
        name = e.get("event")
        if name == "problem_started":
            self.on_problem_started(e)
        elif name == "signal":
            sid, n = e.get("signal_id"), _int(e.get("counter_value"))
            if isinstance(sid, str) and n is not None:
                self.counter[sid] = n
        elif name == "misconception_detected":
            self.on_misconception(e)
        elif name == "rung_transition":
            self.on_transition(e)
        elif name == "stepping_stone":
            self.on_stone(e)
        elif name == "check_question":
            self.on_check(e)
        elif name == "problem_closed":
            self.on_closed(e)
        elif name == "threshold_adjusted":
            self.on_threshold(e)
        elif name == "preference_stated":
            key = PREFERENCE_KEYS.get(str(e.get("preference_type")))
            if key:
                self.add("preference", s(key))
        elif name == "mode_switch":
            if e.get("worked_example_on") is True:
                self.badge = True
                self.add("mode_switch", s("rowModeSwitchDetail"))
        elif name == "worked_example_shown":
            self.add("example_shown", s("rowExampleShownDetail", skill=self.skill_name(self.skill)))
        elif name == "followup_result":
            self.on_followup(e)
        elif name == "mode_return":
            self.badge = False
            n = _int(e.get("trigger_followup_fail_count"))
            if n is not None:
                self.add("mode_return", s("rowModeReturnDetail", n=ltr(n)))
        elif name in ("artifact_event", "artifact_failed"):
            self.artifact(e)

    def on_problem_started(self, e: Mapping[str, Any]) -> None:
        skill = e.get("skill_id")
        n = _int(e.get("problem_seq"))
        if not isinstance(skill, str) or n is None:
            return
        self.skill, self.problem_n = skill, n
        self.artifact_rows, self.overflow = 0, None
        if skill not in self.order:
            self.order.append(skill)
            self.grade_of[skill] = _int(e.get("grade")) or self.ctx.grade
            self.main_outcomes[skill], self.closes[skill] = [], []
        self.add("problem_start", s("rowProblemStartDetail", n=ltr(n), skill=self.skill_name(skill)))

    def on_misconception(self, e: Mapping[str, Any]) -> None:
        mc = e.get("mc_id")
        info = self.cat.misconceptions.get(str(mc))
        if info is None:
            return
        self.mcs[str(mc)] = self.mcs.get(str(mc), 0) + 1
        skill = e.get("skill_id") if isinstance(e.get("skill_id"), str) else None
        self.mc_skill.setdefault(str(mc), skill or (info.get("skill_ids") or [""])[0])
        name = str(info.get("name_he") if self.lang == "he" else info.get("name_en"))
        self.add("misconception", join([name, ltr(mc)], " "))

    def on_transition(self, e: Mapping[str, Any]) -> None:
        frm, to, trig = _int(e.get("from")), _int(e.get("to")), e.get("trigger_signal_ids")
        if frm is None or to is None or not isinstance(trig, list) or frm == to:
            return
        a, b = self.rung_name(frm, False, frm), self.rung_name(to, True, frm)
        if to == 3:
            self.rung3_from_stone = frm == 2
        reason = self.reason([str(t) for t in trig], frm, to)
        if a is None or b is None or reason is None:
            return
        self.add(
            "escalation" if to > frm else "de_escalation",
            s("rowEscalationDetail", **{"from": s(a), "to": s(b), "reason": reason}),
        )

    def on_stone(self, e: Mapping[str, Any]) -> None:
        if e.get("used") is not True:
            return  # a skipped stone is a logged decision, never a row (ADR-0011 guardrail 5)
        reason = str(e.get("reason_code"))
        if reason not in STONE_REASONS:
            return
        parts: list[Msg] = [s("rowSteppingStoneDetail", reason=s(f"stoneReason_{reason}"))]
        raw = e.get("outcome")
        if (
            raw is not None
        ):  # a stone still open (in-progress view) has no outcome yet and shows no outcome part
            key = STONE_OUTCOME_KEYS.get(str(raw))
            if key is None:
                raise ValueError(
                    "unmapped stepping_stone outcome"
                )  # an error, never a silent omission (D-S11-02)
            parts.append(s("rowSteppingStoneOutcome", outcome=s(key)))
        self.add("stepping_stone", join(parts, ". "))

    def on_check(self, e: Mapping[str, Any]) -> None:
        """One row for every check_question event (D-S11-03); the attempt number is read from the event, never recomputed."""
        level, n = LEVEL_KEYS.get(str(e.get("level"))), _int(e.get("attempt_number"))
        if level is None or n is None:
            raise ValueError("check_question without a known level and attempt number")
        res = CHECK_RESULT_KEYS[
            normalize_result(e.get("result"))
        ]  # an unknown result word raises (content-free)
        self.add("check_question", s("rowCheckDetail", level=s(level), n=ltr(n), result=s(res)))

    def on_closed(self, e: Mapping[str, Any]) -> None:
        outcome, role = str(e.get("outcome")), str(e.get("role"))
        if outcome not in OUTCOME_KEYS:
            return
        self.closed_any = True
        not_secured = e.get("skill_not_secured") is True
        if self.skill is not None:
            self.closes[self.skill].append((role, outcome, not_secured))
            if role == MAIN:
                self.main_outcomes[self.skill].append(outcome)
        shown = s("outcomeNotSecured") if not_secured else s(OUTCOME_KEYS[outcome])
        parts: list[Msg] = [s("rowProblemClosedDetail", outcome=shown)]
        if role in ROLE_KEYS:
            parts.append(s(ROLE_KEYS[role]))
        self.add("problem_closed", join(parts))

    def on_threshold(self, e: Mapping[str, Any]) -> None:
        param, cause = str(e.get("parameter")), str(e.get("cause"))
        old, new = _int(e.get("old")), _int(e.get("new"))
        if param not in THRESHOLD_PARAMS or cause not in CAUSES or old is None or new is None:
            return
        self.thresholds[param] = new
        self.add(
            "threshold_adjustment",
            s(
                "rowThresholdDetail",
                param=s(f"thresholdParam_{param}"),
                old=ltr(old),
                new=ltr(new),
                cause=s(f"cause_{cause}"),
            ),
        )

    def on_followup(self, e: Mapping[str, Any]) -> None:
        try:
            result = normalize_result(e.get("result"))
        except ValueError:
            return
        if result == CORRECT:
            self.add("followup", s("rowFollowupDetail", result=s("resultPass")))
        elif result == INCORRECT:
            parts: list[Msg] = [s("resultFail")]
            n = _int(e.get("consecutive_fail_count"))
            if n is not None:
                parts.append(s("rowFollowupFailCount", n=ltr(n)))
            self.add("followup", s("rowFollowupDetail", result=join(parts)))

    # -- regions
    def not_secured(self, skill: str) -> bool:
        """Flagged on a close, and no later main problem of the skill solved alone (config `skill_not_secured_cap`)."""
        flagged = False
        for role, outcome, ns in self.closes[skill]:
            if ns:
                flagged = True
            elif flagged and role == MAIN and outcome == "solved_alone":
                flagged = False
        return flagged

    def summary(self) -> list[dict[str, Any]]:
        out = []
        for skill in self.order:
            outcomes = self.main_outcomes[skill]
            info = self.cat.skills.get(skill, {})
            ns = self.not_secured(skill)
            state = mastery_state(outcomes, ns, self.cat.mastery)
            out.append(
                {
                    "skill": self.skill_name(skill),
                    "grade": self.grade_of[skill],
                    "solved_alone": outcomes.count("solved_alone"),
                    "solved_guided": outcomes.count("solved_guided"),
                    "solution_shown": outcomes.count("shown_solution"),
                    "not_secured": ns,
                    "mastery": s(MASTERY_KEYS.get(state, "masteryInProgress")),
                    "source": s(source_badge(info.get("source"))),
                }
            )
        return out

    def misconception_list(self) -> list[dict[str, Any]]:
        out = []
        for mc, count in self.mcs.items():  # dict order is the first-detection order
            info = self.cat.misconceptions[mc]
            out.append(
                {
                    "id": mc,
                    "name": str(info.get("name_he") if self.lang == "he" else info.get("name_en")),
                    "skill": self.skill_name(self.mc_skill.get(mc)),
                    "count": count,
                }
            )
        return out


def build_teacher_view(
    events: Sequence[Mapping[str, Any]], ctx: ViewContext, catalog: ViewCatalog, lang: str
) -> dict[str, Any]:
    """The view for one (not yet ended) session. An ended session has no view at all (HTTP 410 in the route)."""
    lang = "he" if lang == "he" else "en"
    w = _Walk(events, ctx, catalog, lang)
    status = "completed" if ctx.completed else "in_progress"
    header = {
        "status": status,
        "persona": ctx.persona_id,
        "grade": ctx.grade,
        "track": ctx.track,
        "lang": ctx.lang if ctx.lang in ("he", "en") else "he",
        "curriculum_version": catalog.curriculum_version,
        "ladder_version": catalog.ladder_version,
        "worked_example_badge": w.badge,
    }
    if not ctx.completed and not w.closed_any:
        return {"header": header, "notice": "inProgressNoProblem"}  # W8a: no regions, no counts
    return {
        "header": header,
        "notice": None,
        "summary": w.summary(),
        "misconceptions": w.misconception_list(),
        "path": w.rows,
    }
