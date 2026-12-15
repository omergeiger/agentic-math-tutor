"""Deterministic free-try input matcher (docs/pedagogy/free-try-matcher.md sections 3 to 5, decision D-16).

`Matcher.route(text, ctx) -> RouteResult` is a pure function: no clock, no random, no I/O, no model, stable sorts only, no
fuzzy distance. It decides which bank problem (or which reply kind) a typed turn leads to. It never solves, hints or answers the
typed text, and the result carries only coded values: no text, no math span, no matched cue (minors-privacy rules 1, 2, 6).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Any

from amt.freetry.data import MAIN, Cue, FreeTryData, Item, Topic
from amt.freetry.text import _DOLLAR, canonical, parse, shapes_hit
from amt.tutor.signals import SignalRules
from amt.tutor.signals import normalize as ladder_normalize

# turn classes (section 3, step 4)
EMPTY = "empty"
OFFER_SELECTION = "offer_selection"
ANSWER_ATTEMPT = "answer_attempt"
STATED_PREFERENCE = "stated_preference"
FREE_REQUEST = "free_request"
HELP_REQUEST = "help_request"
NEGATIVE_REPLY = "negative_reply"
OTHER = "other"

# routes and reason codes (section 9)
MATCHED, OFFER_SELECTED, QUEUED, FALLBACK = "matched", "offer_selected", "queued", "fallback"
SCOPE_LIMIT, OUT_OF_SUBSET, NOT_FOR_GRADE = "scope_limit", "out_of_subset", "not_for_grade"

_NUMBER = r"-?\d+(?:\.\d+)?(?:/\d+)?"
_MAX_HEDGE_WORDS = 3
_BARE_NUMBER_PARENS = re.compile(r"\((-?\d+(?:\.\d+)?)\)")  # `(13)/(3)` from `\frac{13}{3}` reads as `13/3`
_VAR_NUM = rf"(?:[xy]=)?{_NUMBER}"
_ANSWER_SHAPES = {  # canonical forms of an answer of each type the matcher can parse
    "number": rf"{_VAR_NUM}",
    "inequality": rf"[xy](?:<=|>=|<|>){_NUMBER}|{_NUMBER}(?:<=|>=|<|>)[xy]",
    "ordered_pair": rf"\({_NUMBER},{_NUMBER}\)",
    "number_set": rf"\(?{_VAR_NUM}(?:,{_VAR_NUM})*\)?",
    "equation": r"y=.+",
}


def _answer_token(w: str) -> bool:
    core = w.rstrip(",.;:!?")
    if not core or not re.fullmatch(r"[0-9a-z+\-*/=<>^().,%{}]+", core):
        return False
    return (
        any(c.isdigit() or c in "=<>" for c in core) or core in ("x", "y") or all(c in "+-*/" for c in core)
    )


@dataclass(frozen=True)
class OpenProblem:
    """What the matcher needs of the open problem: its ref, role and statement spans. Session memory only."""

    ref: str
    role: str
    spans: frozenset[str]
    answer_type: str


@dataclass(frozen=True)
class Ctx:
    lang: str
    grade: int
    track: str
    open: OpenProblem | None = None
    pending_offer: tuple[str, ...] = ()
    used_ids: frozenset[str] = frozenset()


@dataclass(frozen=True)
class RouteResult:
    """One turn's route. Coded fields only; `item_ref` is a bank id (a problem to open), never student content."""

    cls: str
    route: str | None = None
    reason_code: str | None = None
    match_kind: str = "none"
    skill_id: str | None = None
    topic_group: str | None = None
    score: int | None = None
    tie_break_used: bool = False
    help_cue_present: bool = False
    track_relaxed: bool = False
    item_ref: str | None = None
    ambiguous_example: bool = False


@dataclass(frozen=True)
class _Hit:
    start: int
    end: int
    skill: str
    cat: str  # phrase | term | weak


class Matcher:
    def __init__(self, data: FreeTryData, ladder: dict[str, object]) -> None:
        self._d = data
        self._ladder = ladder
        self._rules: dict[str, SignalRules] = {}

    def _signal_rules(self, track: str) -> SignalRules:
        if track not in self._rules:
            self._rules[track] = SignalRules(self._ladder, track)
        return self._rules[track]

    # ---- cue matching -----------------------------------------------------------------------------------------------
    def _tok_eq(self, token: str, cue_tok: str, first: bool) -> bool:
        if token == cue_tok:
            return True
        if cue_tok.isascii() and cue_tok.isalpha() and len(token) >= 4 and token.endswith("s"):
            return token[:-1] == cue_tok  # English plural strip (a Latin token of 4+ letters ending in s)
        hebrew = bool(re.match(r"[א-ת]", cue_tok))
        return first and hebrew and len(token) > 1 and token[0] in self._d.prefixes and token[1:] == cue_tok

    def find(self, words: Sequence[str], cue: Cue) -> list[int]:
        """Start positions of `cue` at token boundaries, contiguous; Hebrew prefix tolerance on the first token only."""
        n = len(cue)
        return [
            i
            for i in range(len(words) - n + 1)
            if all(self._tok_eq(words[i + j], cue[j], j == 0) for j in range(n))
        ]

    def _topic_hit(self, words: Sequence[str], topic: Topic) -> bool:
        wordset = set(words)
        for group, latin in zip(topic.groups, topic.latin, strict=True):
            if not (latin & wordset or any(self.find(words, c) for c in group)):
                return False
        return True

    def _skill_hits(self, words: Sequence[str]) -> list[_Hit]:
        hits: list[_Hit] = []
        for sid, sc in self._d.skill_cues.items():
            for cue in sc.phrases:
                hits += [_Hit(i, i + len(cue), sid, "phrase") for i in self.find(words, cue)]
            for tc in sc.terms:
                for form in tc.forms:
                    hits += [
                        _Hit(i, i + len(form), sid, "weak" if tc.weak else "term")
                        for i in self.find(words, form)
                    ]
        return hits

    @staticmethod
    def _longest_wins(hits: list[_Hit]) -> list[_Hit]:
        """Overlapping cue spans: the longest wins, the shorter is ignored (`square root` beats `root`). Identical spans stay."""
        accepted: list[tuple[int, int]] = []
        for start, end in sorted({(h.start, h.end) for h in hits}, key=lambda s: (s[0] - s[1], s[0])):
            if not any(start < e and s < end for s, e in accepted):
                accepted.append((start, end))
        keep = set(accepted)
        return [h for h in hits if (h.start, h.end) in keep]

    def _scores(self, hits: list[_Hit], shape_by_skill: set[str]) -> dict[str, int]:
        """score = capped phrase + capped term + capped weak + capped shape (section 5 step 4); a span scores once per skill."""
        w, caps = self._d.weights, self._d.caps
        out: dict[str, int] = {}
        for sid in sorted(self._d.skill_cues.keys() | shape_by_skill):
            best: dict[tuple[int, int], str] = {}
            for h in (x for x in hits if x.skill == sid):
                cur = best.get((h.start, h.end))
                if cur is None or _rank(h.cat) < _rank(cur):
                    best[(h.start, h.end)] = h.cat
            n = {c: sum(1 for v in best.values() if v == c) for c in ("phrase", "term", "weak")}
            score = (
                min(caps["phrase"], w["phrase"] * n["phrase"])
                + min(caps["term"], w["term"] * n["term"])
                + min(caps["weak_term"], w["weak_term"] * n["weak"])
                + (min(caps["shape"], w["shape"]) if sid in shape_by_skill else 0)
            )
            if score:
                out[sid] = score
        return out

    # ---- classification ---------------------------------------------------------------------------------------------
    def _ordinal(self, norm: str, ctx: Ctx) -> int | None:
        """The whole message equals an ordinal of the pending offer (both language tables: students mix, section 2)."""
        if not ctx.pending_offer:
            return None
        key = norm.replace("$", "").strip().rstrip(".)(:!").strip()  # the client sends a typed `2` as `$2$`
        n = self._d.ordinals.get(key)
        return n if n is not None and 1 <= n <= len(ctx.pending_offer) else None

    def parse_answer(self, norm: str, answer_type: str) -> str | None:
        """The canonical candidate answer of the type the open problem expects, or None (section 3, class 2). A span with the
        unknown still inside an expression (`7x - 4 = 24`) is not a candidate; up to three hedge words around it are allowed."""
        # The client sends typed math as TeX inside `$...$` (`x > 13/3` arrives as `$x > \frac{13}{3}$`, `x <= 3` as
        # `$x \le 3$`): canonicalize each run first, so the shapes below see `x>(13)/(3)` and `x<=3`, not TeX words.
        norm = _DOLLAR.sub(lambda m: f" {canonical((m.group(1) or m.group(2)).strip())} ", norm)
        words = [w for w in norm.replace("$", " ").split() if w]
        math = [w for w in words if _answer_token(w)]
        rest = [w for w in words if not _answer_token(w)]
        if not math or len(rest) > _MAX_HEDGE_WORDS:
            return None
        math[-1] = math[-1].rstrip(",.;:!?")  # a comma inside the answer stays: `(2, 3)`, `2, 3`
        pattern = _ANSWER_SHAPES.get(answer_type)
        if pattern is None:
            return None  # multi_part, enum and the rest: no parser yet (D-G44-06), so the turn is not an answer attempt
        for sep in (",", "") if answer_type == "number_set" else ("",):
            c = _BARE_NUMBER_PARENS.sub(r"\1", canonical(sep.join(m.rstrip(".;:!?") for m in math)))
            if re.fullmatch(pattern, c):
                return c
        return None

    # ---- the route --------------------------------------------------------------------------------------------------
    def route(self, text: str, ctx: Ctx) -> RouteResult:  # noqa: C901 - the pipeline of section 3 in one place
        d = self._d
        norm, truncated = d.normalize(text)
        if not norm.strip():
            return RouteResult(EMPTY, FALLBACK, "empty_input")
        n = self._ordinal(norm, ctx)
        if n is not None:
            ref = ctx.pending_offer[n - 1]
            item = d.by_ref[ref]
            return RouteResult(
                OFFER_SELECTION, OFFER_SELECTED, "ordinal", "none", item.skill_id, item_ref=ref
            )
        if ctx.open is not None and self.parse_answer(norm, ctx.open.answer_type) is not None:
            return RouteResult(ANSWER_ATTEMPT)
        parsed = parse(norm)
        spans = list(parsed.spans)
        if (
            ctx.open is not None
        ):  # R-2: a span equal to the open problem is a restatement, never a new request
            spans = [s for s in spans if s not in ctx.open.spans]
        words = parsed.words
        rules = self._signal_rules(ctx.track)
        help_flag = any(self.find(ladder_normalize(norm), c) for c in rules.help_cues)
        if ctx.open is not None:
            if any(self.find(words, c) for c in d.explicit_example):
                return RouteResult(STATED_PREFERENCE, help_cue_present=help_flag)
            if any(self.find(words, c) for c in d.ambiguous_example):
                return RouteResult(STATED_PREFERENCE, help_cue_present=help_flag, ambiguous_example=True)
        # class 4: free_request
        scope = next((t for t in d.scope_topics if self._topic_hit(words, t)), None)
        oos = next((t for t in d.oos_topics if self._topic_hit(words, t)), None)
        shape_ids = [sid for sid, _ in d.shapes]
        hit_shapes = shapes_hit(spans, shape_ids)
        shape_skills = {s for sid, skills in d.shapes if sid in hit_shapes for s in skills}
        hits = self._longest_wins(self._skill_hits(words))
        scores = self._scores(hits, shape_skills)
        best = max(scores.values(), default=0)
        other_span = bool(
            spans
        )  # a span that is not a candidate answer (class 2 failed) and not the open problem
        if not (scope or oos or hit_shapes or best >= d.min_score or other_span):
            return self._ladder_or_other(norm, ctx, rules, help_flag, truncated)
        base = RouteResult(FREE_REQUEST, help_cue_present=help_flag)
        res = self._free_request(base, ctx, spans, scope, oos, hit_shapes, scores, shape_skills)
        if res.route == FALLBACK and truncated and res.reason_code == "no_match":
            res = _with(res, reason_code="input_too_long")
        return res

    def _ladder_or_other(
        self, norm: str, ctx: Ctx, rules: SignalRules, help_flag: bool, truncated: bool
    ) -> RouteResult:
        if ctx.open is not None:
            tokens = ladder_normalize(norm)
            if rules.is_help_request(tokens):
                return RouteResult(HELP_REQUEST, help_cue_present=help_flag)
            if rules.is_negative_reply(tokens):
                return RouteResult(NEGATIVE_REPLY)
            return RouteResult(OTHER)
        reason = "input_too_long" if truncated else "no_match"
        return RouteResult(OTHER, FALLBACK, reason, help_cue_present=help_flag)

    def _free_request(
        self,
        base: RouteResult,
        ctx: Ctx,
        spans: list[str],
        scope: Topic | None,
        oos: Topic | None,
        hit_shapes: set[str],
        scores: dict[str, int],
        shape_skills: set[str],
    ) -> RouteResult:
        d = self._d
        in_open = ctx.open is not None
        topic_reason = "current_problem_open" if in_open else "phrase_or_term"
        if scope is not None:  # 1. scope guard (AC-06.6): wins over everything, in every grade and track
            return _with(
                base,
                route=SCOPE_LIMIT,
                reason_code=topic_reason,
                match_kind="phrase_or_term",
                topic_group=scope.id,
            )
        best = max(scores.values(), default=0)
        if oos is not None and best < d.min_score:  # 2. out-of-subset guard (AC-06.4)
            return _with(
                base,
                route=OUT_OF_SUBSET,
                reason_code=topic_reason,
                match_kind="phrase_or_term",
                topic_group=oos.id,
            )
        exact = next((d.index[s] for s in spans if s in d.index), None)  # 3. exact problem match
        skill: str | None
        score: int | None
        tie = False
        if exact is not None:
            skill, kind, score = exact.skill_id, "exact_problem", None
        else:  # 4. skill score
            cands = {s: v for s, v in scores.items() if v >= d.min_score}
            if not cands:
                arithmetic = "pure_arithmetic" in hit_shapes
                return _with(
                    base, route=FALLBACK, reason_code="off_bank_arithmetic" if arithmetic else "no_match"
                )
            skill, tie = self._pick_skill(cands, shape_skills, ctx.grade)
            score = cands[skill]
            kind = "shape" if skill in shape_skills else "phrase_or_term"
        base = _with(base, skill_id=skill, match_kind=kind, score=score, tie_break_used=tie)
        if not d.eligible_skill(skill):  # 5. eligibility
            return _with(base, route=OUT_OF_SUBSET, reason_code=kind, topic_group=skill)
        if not d.skill_in_grade(skill, ctx.grade):
            return _with(base, route=NOT_FOR_GRADE, reason_code=kind)
        picked, relaxed = self.pick_item(skill, ctx, exact)  # 6. problem pool
        if picked is None:
            return _with(base, route=FALLBACK, reason_code="no_items_for_skill")
        base = _with(base, item_ref=picked.ref, track_relaxed=relaxed)
        if in_open:
            return _with(base, route=QUEUED, reason_code="current_problem_open")
        return _with(base, route=MATCHED, reason_code=kind)

    def _pick_skill(self, cands: dict[str, int], shape_skills: set[str], grade: int) -> tuple[str, bool]:
        d = self._d
        top = max(cands.values())
        ranked = sorted(cands.items(), key=lambda kv: (-kv[1], kv[0]))
        if len(ranked) == 1 or ranked[0][1] - ranked[1][1] >= d.margin:
            return ranked[0][0], False
        rest = [s for s, v in cands.items() if v == top]  # tie_break_order, data-driven order of the steps
        order = {s: i for i, s in enumerate(d.demo_order)}
        for step in d.cues["thresholds"]["tie_break_order"]:
            if len(rest) == 1:
                break
            if step == "has_shape_hit":
                keep = [s for s in rest if s in shape_skills]
            elif step == "session_grade_in_skill_grades":
                keep = [s for s in rest if d.skill_in_grade(s, grade)]
            elif step == "earlier_in_demo_subset_suggested_demo_order":
                m = min(order.get(s, len(order)) for s in rest)
                keep = [s for s in rest if order.get(s, len(order)) == m]
            elif step == "skill_id_ascending":
                keep = [min(rest)]
            else:  # higher_score: all of `rest` already share the top score
                keep = rest
            rest = keep or rest
        return min(rest), True  # skill id ascending is the last resort even when the data list omits it

    def pick_item(self, skill: str, ctx: Ctx, exact: Item | None = None) -> tuple[Item | None, bool]:
        """problem_pick_order (section 5 step 6): the exact item, else the track item nearest the target, else any track."""
        d = self._d
        mains = d.mains(skill, ctx.grade)
        if exact is not None and exact in mains and exact.ref not in ctx.used_ids:
            return exact, False
        unused = [i for i in mains if i.ref not in ctx.used_ids]
        target = d.difficulty_target.get(ctx.track, 2)

        def key(i: Item) -> tuple[int, int, int]:
            diff = i.difficulty if i.difficulty is not None else target
            return (abs(diff - target), diff, i.order)  # nearest the target, lower on a tie, then file order

        on_track = [i for i in unused if i.tracks is None or ctx.track in i.tracks]
        if on_track:
            return min(on_track, key=key), False
        if unused:
            return min(unused, key=lambda i: (i.difficulty if i.difficulty is not None else 0, i.order)), True
        return None, False

    def offer(self, ctx: Ctx) -> list[Item]:
        """Up to `offer_size` bank problems for the grade, one main item per distinct skill (section 7)."""
        out: list[Item] = []
        for sid in self._d.pool_skills(ctx.grade):
            item, _ = self.pick_item(sid, ctx)
            if item is not None:
                out.append(item)
            if len(out) == self._d.offer_size:
                break
        return out


def _rank(cat: str) -> int:
    return {"phrase": 0, "term": 1, "weak": 2}[cat]


def _with(r: RouteResult, **kw: Any) -> RouteResult:
    return replace(r, **kw)


# ---- answer equivalence for free-try problems (number and canonical-string forms only, no algebra; D-G44-06 owns the real checker) --
def _num(s: str) -> Fraction | None:
    """`3`, `-2.5`, `13/3`, `1.5/2` as an exact number; None for a zero denominator or anything else."""
    top, _, bottom = s.partition("/")
    try:
        return Fraction(top) / Fraction(bottom) if bottom else Fraction(top)
    except (ValueError, ZeroDivisionError):
        return None


def _numbers(s: str) -> list[Fraction]:
    """Every number in a pair or set; empty (never equal to the key) when one of them is not a number, e.g. `1/0`."""
    out = [_num(x) for x in re.findall(_NUMBER, s)]
    return [] if None in out else [v for v in out if v is not None]


def _flip(rel: str) -> str:
    return {"<": ">", ">": "<", "<=": ">=", ">=": "<="}[rel]


def _ineq(c: str) -> tuple[str, str, Fraction] | None:
    """(variable, relation, bound) with the variable on the left: `3<x` gives `("x", ">", 3)`; `y<=3` never equals `x<=3`."""
    m = re.fullmatch(rf"([xy])(<=|>=|<|>)({_NUMBER})", c)
    if m and (v := _num(m.group(3))) is not None:
        return m.group(1), m.group(2), v
    m = re.fullmatch(rf"({_NUMBER})(<=|>=|<|>)([xy])", c)
    if m and (v := _num(m.group(1))) is not None:
        return m.group(3), _flip(m.group(2)), v
    return None


def answers_equal(answer_type: str, expected: str, given: str) -> bool:
    """Compare a typed candidate with the bank key by number or by canonical string (`x > 3` equals `3 < x`). Never evaluates text."""
    e, g = canonical(expected), canonical(given)
    if answer_type == "number":
        a, b = _num(re.sub(r"^[xy]=", "", e)), _num(re.sub(r"^[xy]=", "", g))
        return a is not None and a == b
    if answer_type == "inequality":
        parsed = _ineq(e)
        return parsed is not None and parsed == _ineq(g)
    if answer_type == "ordered_pair":
        return _numbers(e) == _numbers(g) != []
    if answer_type == "number_set":
        return set(_numbers(e)) == set(_numbers(g)) != set()
    return e == g


__all__ = ["Ctx", "Matcher", "OpenProblem", "RouteResult", "answers_equal", "MAIN"]
