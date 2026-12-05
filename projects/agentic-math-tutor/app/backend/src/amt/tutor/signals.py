"""Deterministic student-text signal engine (D-S2-09, Slice 3; docs/pedagogy/escalation-ladder.md section 10).

The engine reads one typed turn, classifies it as exactly one of `answer_attempt`, `help_request`, `negative_reply`, `other`,
updates the per-problem counters and writes `signal` events (signal id plus counter value). It never asks the LLM.
All cues, limits and filler words come from ladder-config `student_text_signals` (data), none are in this file.

Privacy (minors-privacy rules 1 and 6): the text exists only inside `classify`; it is neither stored, logged nor returned.
The result carries the class, a correctness flag and counters, never the text, the normalized text or the matched cue.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Protocol

from amt.tutor.events import make_event, record
from amt.tutor.state import SignalCounters, TutorState

ANSWER_ATTEMPT = "answer_attempt"
HELP_REQUEST = "help_request"
NEGATIVE_REPLY = "negative_reply"
OTHER = "other"

_NIQQUD = re.compile("[֑-ׇ]")
_MATH_SPAN = re.compile(r"\$\$.*?\$\$|\$.*?\$", re.S)
_REPEATED = re.compile(r"([?!,;:])\1+")
_ELLIPSIS = re.compile(r"\.{2,}")
_TRAILING = ",.;:!?"
_MATH_TOKEN = re.compile(r"[0-9a-z+\-*/=<>^().,%]*")
_ANSWER_TOKEN = re.compile(r"[0-9+\-*/=<>^().,%]+|[xyz]")  # a symbol run, or a lone variable
_PREFIX_NUMBER = re.compile(r"^[א-ת]-")  # "ב-2": a Hebrew prefix glued to a number sits inside a sentence
_HE = re.compile(r"[א-ת]")


@dataclass(frozen=True)
class AnswerResult:
    parsed: bool
    correct: bool = False


class AnswerChecker(Protocol):
    """The answer checker owns parsing and equivalence; the LLM never marks an answer (D-S2-09)."""

    def check(self, text: str, expected: Sequence[str]) -> AnswerResult: ...


def normalize(text: str, prefixes: Collection[str] = ()) -> list[str]:
    """Section 10.1 on the cue-matching form: NFKC, trim, no niqqud, lowercase, collapse punctuation, mask math, tokenize."""
    t = unicodedata.normalize("NFKC", text).strip()
    t = _NIQQUD.sub("", t).lower()
    t = _MATH_SPAN.sub(" ", t)
    t = _REPEATED.sub(r"\1", t)
    t = _ELLIPSIS.sub(" ... ", t)
    t = re.sub(r"\s+\?", " ?", t)
    tokens = []
    for tok in t.split():
        core = tok.rstrip(_TRAILING) if tok not in ("?", "...") else tok
        bare = _PREFIX_NUMBER.sub("", core)  # "ב-2": the number is math, the glued prefix is not a word
        if core and not _is_math(bare):
            tokens.append(core)
    return tokens


def _is_math(token: str) -> bool:
    return any(c.isdigit() for c in token) and bool(_MATH_TOKEN.fullmatch(token))


def _tokens(phrase: str) -> tuple[str, ...]:
    return tuple(normalize(phrase))


def _eq(token: str, cue: str, prefixes: Collection[str]) -> bool:
    if token == cue:
        return True
    return bool(_HE.match(cue)) and len(token) > 1 and token[0] in prefixes and token[1:] == cue


def _find(tokens: Sequence[str], cue: Sequence[str], prefixes: Collection[str]) -> list[int]:
    """Start positions where `cue` occurs at token boundaries; Hebrew prefix tolerance on its first token only."""
    n = len(cue)
    return [
        i
        for i in range(len(tokens) - n + 1)
        if _eq(tokens[i], cue[0], prefixes) and all(tokens[i + j] == cue[j] for j in range(1, n))
    ]


class SimpleAnswerChecker:
    """Minimal checker for the mock build: a math span or a short message around a bare number or expression.

    Equivalence is numeric (fractions, decimals) or normalized-string. A real checker (sympy canonical compare, FORMAT.md)
    replaces it behind the `AnswerChecker` protocol; the engine does not change.
    """

    max_words_around_answer = 3  # hedges such as "maybe 7, not sure" still parse as an attempt

    def check(self, text: str, expected: Sequence[str]) -> AnswerResult:
        candidate = self._candidate(text)
        if candidate is None:
            return AnswerResult(parsed=False)
        return AnswerResult(parsed=True, correct=any(self._same(candidate, e) for e in expected))

    def _candidate(self, text: str) -> str | None:
        t = unicodedata.normalize("NFKC", text).strip().lower()
        span = _MATH_SPAN.search(t)
        if span:
            return span.group(0).strip("$").strip() or None
        words, math = [], []
        for tok in t.split():
            core = tok.rstrip(_TRAILING)
            if core and _ANSWER_TOKEN.fullmatch(core) and not _PREFIX_NUMBER.match(core):
                math.append(core)
            elif core:
                words.append(core)
        if not any(c.isdigit() for m in math for c in m) or len(words) > self.max_words_around_answer:
            return None
        return "".join(math)

    @staticmethod
    def _number(s: str) -> Fraction | None:
        try:
            return Fraction(s.replace(" ", "").replace("x=", "").replace("y=", ""))
        except (ValueError, ZeroDivisionError):
            return None

    def _same(self, a: str, b: str) -> bool:
        na, nb = self._number(a), self._number(b)
        if na is not None and nb is not None:
            return na == nb
        return re.sub(r"[\s$]", "", a) == re.sub(r"[\s$]", "", b.lower())


@dataclass(frozen=True)
class TurnResult:
    """What the engine learned from one turn. No text."""

    turn_class: str
    correct: bool | None  # only for an answer_attempt
    unaided_correct: bool  # a correct first-attempt answer with no help_request or negative_reply on the step


class SignalRules:
    """Cues and limits read from ladder-config (`student_text_signals`, `negative_reply_list`, `long_pause_rules`)."""

    def __init__(self, ladder: Mapping[str, Any], track: str = "") -> None:
        cfg = ladder["student_text_signals"]
        self.prefixes = frozenset(cfg["hebrew_prefix_tolerance"])
        neg = cfg["negative_reply"]
        entries = list(ladder["negative_reply_list"]["entries"])
        for lang in cfg["match_languages"]:
            entries += neg["additional_entries"].get(lang, [])
        self.negative = [t for e in entries if (t := _tokens(e))]
        self.max_filler = int(neg["max_filler_tokens"])
        self.filler = frozenset(neg["filler_tokens"])
        hr = cfg["help_request"]
        self.help_max_tokens = int(hr["max_tokens_after_math_masking"])
        self.help_cues = [t for lang in cfg["match_languages"] for c in hr["cues"][lang] if (t := _tokens(c))]
        default, tracks = ladder["default"], ladder.get("tracks", {})

        def get(key: str) -> int:
            return int((tracks.get(track) or {}).get(key) or default[key])

        self.wrong_streak_limit = get("wrong_streak")
        self.long_pause_s = get("long_pause_s")
        self.suspended_while = frozenset(ladder["long_pause_rules"]["suspended_while"])
        self.negative_escalate = int(ladder["signals"]["negative_reply"]["escalate_count"])
        self.test_vectors = list(cfg.get("test_vectors", []))

    def is_help_request(self, tokens: Sequence[str]) -> bool:
        return len(tokens) <= self.help_max_tokens and any(
            _find(tokens, cue, self.prefixes) for cue in self.help_cues
        )

    def is_negative_reply(self, tokens: Sequence[str]) -> bool:
        for entry in self.negative:
            for i in _find(tokens, entry, self.prefixes):
                rest = [*tokens[:i], *tokens[i + len(entry) :]]
                if len(rest) <= self.max_filler and all(t in self.filler for t in rest):
                    return True
        return False


class SignalEngine:
    def __init__(
        self, rules: SignalRules, allow: Mapping[str, frozenset[str]], checker: AnswerChecker | None = None
    ) -> None:
        self._rules, self._allow = rules, allow
        self._checker: AnswerChecker = checker or SimpleAnswerChecker()

    @property
    def long_pause_s(self) -> float:
        return float(self._rules.long_pause_s)

    # ---- classification (pure: no state) ----------------------------------------------------------------------------
    def classify(self, text: str, expected: Sequence[str] = ()) -> tuple[str, AnswerResult]:
        """First match wins: answer_attempt, help_request, negative_reply, other (section 10.2)."""
        result = self._checker.check(text, expected) if text.strip() else AnswerResult(parsed=False)
        if result.parsed:
            return ANSWER_ATTEMPT, result
        tokens = normalize(text)
        if self._rules.is_help_request(tokens):
            return HELP_REQUEST, result
        if self._rules.is_negative_reply(tokens):
            return NEGATIVE_REPLY, result
        return OTHER, result

    # ---- counters and events ----------------------------------------------------------------------------------------
    def on_text(self, state: TutorState, text: str, expected: Sequence[str] = ()) -> TurnResult:
        """Classify one typed turn, update the counters and log `signal` events. The text is not kept."""
        cls, ans = self.classify(text, expected)
        c = state.signals
        self.end_pause(state)  # a sent message resets long_pause
        correct: bool | None = ans.correct if cls == ANSWER_ATTEMPT else None
        unaided = False
        if cls == ANSWER_ATTEMPT:
            if ans.correct:
                unaided = c.wrong_streak == 0 and not c.aided_on_step
                self._correct(state)
            else:
                c.wrong_streak += 1
                self._emit(state, "wrong_streak", c.wrong_streak)
        elif cls in (HELP_REQUEST, NEGATIVE_REPLY):
            self._count(state, cls)
        return TurnResult(cls, correct, unaided)

    def on_class(self, state: TutorState, cls: str) -> None:
        """Count a `help_request` or `negative_reply` already classified by the caller (the free-try matcher routes first, so
        the class is known and the text is not read again). Same counters and `signal` events as `on_text`."""
        self.end_pause(state)
        if cls in (HELP_REQUEST, NEGATIVE_REPLY):
            self._count(state, cls)

    def _count(self, state: TutorState, cls: str) -> None:
        c = state.signals
        if cls == HELP_REQUEST:
            c.help_request += 1
            c.aided_on_step = True
            self._emit(state, "help_request", c.help_request)
        else:
            c.negative_reply += 1
            c.aided_on_step = True
            self._emit(state, "negative_reply", c.negative_reply)

    def on_artifact_answer(self, state: TutorState, correct: bool) -> None:
        """An artifact `answer_submitted` counts toward wrong_streak like a typed answer."""
        self.end_pause(state)
        if correct:
            self._correct(state)
        else:
            state.signals.wrong_streak += 1
            self._emit(state, "wrong_streak", state.signals.wrong_streak)

    def on_idle(self, state: TutorState, idle_s: float | None, suspended: Collection[str] = ()) -> bool:
        """Client-reported idle seconds (never a timestamp). Registers once per pause; False when nothing registered."""
        c = state.signals
        if (
            idle_s is None
            or c.pause_registered
            or idle_s < state.thresholds.get("long_pause_s", self._rules.long_pause_s)
        ):
            return False  # no heartbeat means no pause (AC-05.4)
        if self._rules.suspended_while & set(suspended):
            return False
        c.pause_registered = c.long_pause_on_step = True
        c.long_pause += 1
        self._emit(state, "long_pause", c.long_pause)
        return True

    @staticmethod
    def end_pause(state: TutorState) -> None:
        state.signals.pause_registered = False

    def new_step(self, state: TutorState) -> None:
        c = state.signals
        c.wrong_streak, c.aided_on_step, c.other_signal_on_step, c.long_pause_on_step = 0, False, False, False

    def new_problem(self, state: TutorState) -> None:
        state.signals = SignalCounters()

    # ---- rung triggers ----------------------------------------------------------------------------------------------
    def to_rung_2_triggers(self, state: TutorState, socratic_exchanges: int = 0) -> list[str]:
        """Signal ids that justify 1 -> 2 now (transitions.to_rung_2_any_of); empty means stay."""
        c, r = state.signals, self._rules
        out: list[str] = []
        if c.wrong_streak >= state.thresholds.get("wrong_streak", r.wrong_streak_limit):
            out.append("wrong_streak")
        if c.negative_reply >= r.negative_escalate:
            out.append("negative_reply")
        if c.help_request >= 1 and socratic_exchanges >= 1:
            out.append("help_request")
        if c.long_pause_on_step and c.other_signal_on_step:  # "any other signal" on the step (section 10.6)
            out.append("long_pause")
        return out

    def repeated_help_request(self, state: TutorState) -> bool:
        return state.signals.help_request >= 2

    # ---- internals --------------------------------------------------------------------------------------------------
    def _correct(self, state: TutorState) -> None:
        c = state.signals
        c.wrong_streak = 0
        if not c.aided_on_step:
            c.negative_reply = 0  # reset by an unaided correct step
        c.aided_on_step = False

    def _emit(self, state: TutorState, signal_id: str, counter: int) -> None:
        if signal_id != "long_pause":
            state.signals.other_signal_on_step = True
        record(
            state.events,
            make_event(self._allow, "signal", {"signal_id": signal_id, "counter_value": counter}),
        )
