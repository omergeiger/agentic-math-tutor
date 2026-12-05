"""Free-try matcher data (docs/pedagogy/free-try-matcher.md section 1): everything the matcher reads, loaded once at startup.

The cues file, the glossary, the skill map, the demo subset, the problem bank and the persona inline items are DATA; nothing
about topics, weights or Hebrew terms is written in code. Startup validation fails closed (same rule as AC-06.7): an invalid
cues file stops startup, it never degrades to "no match".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from amt.curriculum.loader import Curriculum, CurriculumError
from amt.freetry.text import normalize_text, operators_of, shape_ids_known, statement_spans

_LATIN = re.compile(r"^[a-z0-9' -]+$")
_PAREN = re.compile(r"\s*\([^)]*\)")
MAIN = "main"


class FreeTryDataError(CurriculumError):
    """The cues file or a curriculum reference is invalid. Messages name ids, never student text."""


Cue = tuple[str, ...]  # one cue as lower-case tokens


@dataclass(frozen=True)
class Item:
    """One problem the matcher can index or open. `answer` and `check_pool` are server-side only."""

    ref: str
    skill_id: str
    role: str  # main | check | stepping_stone | example
    difficulty: int | None
    tracks: tuple[str, ...] | None  # None for inline items (no track filter)
    pool_grades: frozenset[int]
    persona_id: str | None
    spans: frozenset[str]
    answer: dict[str, Any]
    check_pool: tuple[str, ...]
    order: int


@dataclass(frozen=True)
class TermCue:
    term_id: str
    forms: tuple[Cue, ...]
    weak: bool


@dataclass(frozen=True)
class SkillCues:
    phrases: tuple[Cue, ...]
    terms: tuple[TermCue, ...]


@dataclass(frozen=True)
class Topic:
    """A scope-limit or out-of-subset topic: each group needs a hit (one group, or all of `all_of`)."""

    id: str
    groups: tuple[tuple[Cue, ...], ...]  # every group must hit; a group hits when any of its cues hits
    latin: tuple[frozenset[str], ...]  # whole Latin tokens, one set per group
    skills: tuple[str, ...]


def _tokens(text: str) -> Cue:
    return tuple(t for t in re.sub(r"[,.;:!?]", " ", text.lower()).split() if t)


def _ordinals(spec: dict[str, Any]) -> dict[str, int]:
    """Digits plus the he and en word tables, merged (a typed ordinal is read in either language)."""
    out: dict[str, int] = {}
    for k, v in spec.items():
        if isinstance(v, dict):
            out.update({str(a).lower(): int(b) for a, b in v.items()})
        else:
            out[str(k)] = int(v)
    return out


def _display(en: str) -> str:
    return _PAREN.sub("", en)


@dataclass
class FreeTryData:
    cues: dict[str, Any]
    max_chars: int
    operators: dict[str, str]
    min_score: int
    weights: dict[str, int]
    caps: dict[str, int]
    margin: int
    offer_size: int
    ordinals: dict[str, int]
    difficulty_target: dict[str, int]
    prefixes: frozenset[str]
    shapes: list[tuple[str, tuple[str, ...]]]
    skill_cues: dict[str, SkillCues]
    scope_topics: list[Topic]
    oos_topics: list[Topic]
    explicit_example: list[Cue]
    ambiguous_example: list[Cue]
    demo_order: list[str]
    closure: frozenset[str]
    grade_skills: dict[int, list[str]]  # demo-subset skills per grade that have a bank file or inline items
    items: list[Item] = field(default_factory=list)
    by_ref: dict[str, Item] = field(default_factory=dict)
    index: dict[str, Item] = field(default_factory=dict)  # canonical span -> first item (file order)
    skill_map: dict[str, dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def load(cls, cur: Curriculum) -> FreeTryData:
        cues = cur.free_try_cues
        if str(cues.get("version")) != cur.version or str(cues.get("curriculum_version")) != cur.version:
            raise FreeTryDataError("free-try-cues version does not match the loaded curriculum")
        inp, th = cues["input"], cues["thresholds"]
        skill_map = cur.skills
        ladder_sig = cur.student_text_signals
        data = cls(
            cues=cues,
            max_chars=int(inp["max_chars"]),
            operators=operators_of(cues),
            min_score=int(th["skill_match_min_score"]),
            weights={k: int(v) for k, v in th["weights"].items()},
            caps={k: int(v) for k, v in th["caps"].items()},
            margin=int(th["ambiguity_margin"]),
            offer_size=int(th["offer_size"]),
            ordinals=_ordinals(th["offer_selection_ordinals"]),
            difficulty_target={k: int(v) for k, v in th["difficulty_target_by_track"].items()},
            prefixes=frozenset(ladder_sig["hebrew_prefix_tolerance"]),
            shapes=[(str(s["id"]), tuple(s["skills"])) for s in cues["shapes"]],
            skill_cues={},
            scope_topics=[],
            oos_topics=[],
            explicit_example=[],
            ambiguous_example=[],
            demo_order=[str(x) for x in cur.demo_subset["planner"]["suggested_demo_order"]],
            closure=frozenset(),
            grade_skills={},
            skill_map=skill_map,
        )
        data._validate_shapes(skill_map)
        glossary = cur.glossary_entries
        weak = set(th["weak_terms"])
        data._load_cues(cur, glossary, weak)
        data._load_topics(glossary, skill_map)
        data._load_subset(cur)
        data._load_items(cur)
        return data

    # ---- validation and loading -----------------------------------------------------------------------------------
    def _validate_shapes(self, skill_map: dict[str, dict[str, Any]]) -> None:
        known = shape_ids_known()
        for sid, skills in self.shapes:
            if sid not in known:
                raise FreeTryDataError(f"shape id has no implementation: {sid}")
            for k in skills:
                if k not in skill_map:
                    raise FreeTryDataError(f"shape {sid} names an unknown skill id: {k}")

    def _forms(self, glossary: dict[str, dict[str, Any]], term_id: str) -> tuple[Cue, ...]:
        g = glossary.get(term_id)
        if g is None:
            raise FreeTryDataError(f"unknown glossary term id: {term_id}")
        forms = [str(g["he"]), _display(str(g["en"]))]
        if g.get("he_plural"):
            forms.append(str(g["he_plural"]))
        forms += [str(f) for f in g.get("he_forms", [])]
        out: list[Cue] = []
        for f in forms:
            t = _tokens(f)
            if t and t not in out:
                out.append(t)
        return tuple(out)

    def _load_cues(self, cur: Curriculum, glossary: dict[str, dict[str, Any]], weak: set[str]) -> None:
        for wid in weak:
            self._forms(glossary, wid)
        for sid, spec in self.cues["skills"].items():
            if sid not in self.skill_map:
                raise FreeTryDataError(f"cues name an unknown skill id: {sid}")
            phrases: list[Cue] = []
            for lang in ("he", "en"):
                for p in spec["phrases"].get(lang, []):
                    t = _tokens(p)
                    if not t or len(t) > 4:
                        raise FreeTryDataError(f"phrase is empty or longer than 4 tokens in skill {sid}")
                    phrases.append(t)
            terms = tuple(TermCue(t, self._forms(glossary, t), t in weak) for t in spec["terms"])
            self.skill_cues[sid] = SkillCues(tuple(phrases), terms)
        for key in ("explicit_worked_example", "ambiguous_worked_example"):
            target = self.explicit_example if key.startswith("explicit") else self.ambiguous_example
            for lang in ("he", "en"):
                for p in self.cues["request_phrases"][key][lang]:
                    t = _tokens(p)
                    if (
                        not t
                    ):  # the 4-token limit of section 1 is for skill `phrases`; request phrases may be longer
                        raise FreeTryDataError(f"empty request phrase in {key}")
                    target.append(t)

    def _topic(
        self, spec: dict[str, Any], glossary: dict[str, dict[str, Any]], skill_map: dict[str, Any]
    ) -> Topic:
        groups_spec = spec.get("all_of") or [spec]
        groups: list[tuple[Cue, ...]] = []
        latin: list[frozenset[str]] = []
        for g in groups_spec:
            cues: list[Cue] = []
            for term_id in g.get("terms", []):
                cues += self._forms(glossary, term_id)
            groups.append(tuple(cues))
            latin.append(frozenset(str(x).lower() for x in g.get("latin_phrases", [])))
        skills = tuple(str(s) for s in spec.get("skills", []))
        if spec.get("relates_to_skill"):
            skills += (str(spec["relates_to_skill"]),)
        for s in skills:
            if s not in skill_map:
                raise FreeTryDataError(f"topic {spec['id']} names an unknown skill id: {s}")
        return Topic(str(spec["id"]), tuple(groups), tuple(latin), skills)

    def _load_topics(self, glossary: dict[str, dict[str, Any]], skill_map: dict[str, Any]) -> None:
        self.scope_topics = [self._topic(t, glossary, skill_map) for t in self.cues["scope_limit_topics"]]
        self.oos_topics = [self._topic(t, glossary, skill_map) for t in self.cues["out_of_subset_topics"]]

    def _load_subset(self, cur: Curriculum) -> None:
        listed: list[str] = []
        for grade, spec in cur.demo_subset["grades"].items():
            ids = [str(s["id"]) for s in spec["skills"]]
            for sid in ids:
                if sid not in self.skill_map:
                    raise FreeTryDataError(f"demo subset names an unknown skill id: {sid}")
            self.grade_skills[int(grade)] = ids
            listed += ids
        seen: set[str] = set()
        stack = list(listed)
        while (
            stack
        ):  # closure over prerequisites; an unknown prerequisite id (an earlier-grade placeholder) is skipped
            sid = stack.pop()
            if sid in seen or sid not in self.skill_map:
                continue
            seen.add(sid)
            stack += [str(p) for p in self.skill_map[sid].get("prerequisites", [])]
        self.closure = frozenset(seen)

    def _load_items(self, cur: Curriculum) -> None:
        grades_of: dict[str, set[int]] = {}
        for grade, ids in self.grade_skills.items():
            for sid in ids:
                grades_of.setdefault(sid, set()).add(grade)
        order = 0
        for skill_id, raw in cur.bank_items:
            self._add(
                Item(
                    ref=str(raw["id"]),
                    skill_id=skill_id,
                    role=str(raw["role"]),
                    difficulty=int(raw["difficulty"]),
                    tracks=tuple(str(t) for t in raw.get("tracks", [])),
                    pool_grades=frozenset(grades_of.get(skill_id, set())),
                    persona_id=None,
                    spans=self._spans(raw),
                    answer=dict(raw["answer"]),
                    check_pool=tuple(str(x) for x in raw.get("check_pool", [])),
                    order=order,
                )
            )
            order += 1
        for persona, raw in cur.inline_items:
            self._add(
                Item(
                    ref=str(raw["id"]),
                    skill_id=persona.skill_id,
                    role=str(
                        raw.get("role") or MAIN
                    ),  # an inline item with no role is the persona's main problem
                    difficulty=None,
                    tracks=None,
                    pool_grades=frozenset({persona.grade}),
                    persona_id=persona.id,
                    spans=self._spans(raw),
                    answer=dict(raw.get("answer", {})),
                    check_pool=(),
                    order=order,
                )
            )
            order += 1
        for item in self.items:
            for span in sorted(item.spans):
                self.index.setdefault(
                    span, item
                )  # first in file order wins; the index covers ALL items, eligible or not

    def _spans(self, raw: dict[str, Any]) -> frozenset[str]:
        out: set[str] = set()
        for lang in ("en", "he"):
            out |= statement_spans(str(raw["statement"][lang]), self.operators)
        return frozenset(out)

    def _add(self, item: Item) -> None:
        if item.ref in self.by_ref:
            raise FreeTryDataError(f"duplicate item id: {item.ref}")
        self.items.append(item)
        self.by_ref[item.ref] = item

    # ---- queries (pure) -------------------------------------------------------------------------------------------
    def normalize(self, text: str) -> tuple[str, bool]:
        return normalize_text(text, self.max_chars, self.operators)

    def eligible_skill(self, skill_id: str) -> bool:
        """In the demo-subset closure, not deprecated, not `scope: later` or `moe_only` (AC-06.1, AC-06.4)."""
        sk = self.skill_map.get(skill_id)
        return (
            sk is not None
            and skill_id in self.closure
            and not sk.get("deprecated")
            and sk.get("scope") not in ("later", "moe_only")
        )

    def skill_in_grade(self, skill_id: str, grade: int) -> bool:
        return grade in [int(g) for g in self.skill_map[skill_id].get("grades", [])]

    def mains(self, skill_id: str, grade: int) -> list[Item]:
        return [i for i in self.items if i.skill_id == skill_id and i.role == MAIN and grade in i.pool_grades]

    def pool_skills(self, grade: int) -> list[str]:
        """Skills with at least one main item in this grade's pool: demo order first, then inline-only skills by persona id."""
        have = {i.skill_id for i in self.items if i.role == MAIN and grade in i.pool_grades}
        ordered = [s for s in self.demo_order if s in have]
        rest = sorted(
            (i.persona_id or "", i.skill_id)
            for i in self.items
            if i.skill_id in have and i.skill_id not in ordered
        )
        for _, sid in rest:
            if sid not in ordered:
                ordered.append(sid)
        return ordered

    def skill_name(self, skill_id: str, lang: str) -> str:
        sk = self.skill_map[skill_id]
        return str(sk.get(lang) or sk["en"])
