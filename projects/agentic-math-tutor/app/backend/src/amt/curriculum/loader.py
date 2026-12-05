"""Read-only curriculum access (ADR-0004): glossary and problem bank loaded from versioned YAML at startup.

Full schema and cross-file validation belong to the curriculum slice; this loader only fails loudly on missing files.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

import yaml

from amt.tutor.events import TriggerReasons

_VERSION_DIR = re.compile(r"^v(\d+)\.(\d+)$")


class CurriculumError(RuntimeError):
    pass


def pick_version(root: Path, wanted: str | None) -> str:
    if wanted:
        if not (root / f"v{wanted}").is_dir():
            raise CurriculumError(f"curriculum version {wanted} not found")
        return wanted
    versions = sorted(
        (tuple(int(x) for x in m.groups()), d.name[1:])
        for d in root.iterdir()
        if d.is_dir() and (m := _VERSION_DIR.match(d.name))
    )
    if not versions:
        raise CurriculumError("no curriculum version directories found")
    return versions[-1][1]


def _load(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CurriculumError(f"missing curriculum file: {path.name}") from exc


_NOTE = re.compile(r"\s*\([^)]*\)")
_MATH = re.compile(r"(\$\$.*?\$\$|\$.*?\$)", re.S)
_UNIT_POWER = re.compile(r"\b([A-Za-z]{1,3})\^(\d)\b")


def _display(en: str) -> str:
    """English display form of a glossary term: the disambiguation note in parentheses is for authors, not for the student."""
    return _NOTE.sub("", en)


def _units(statement: str) -> str:
    """Wrap a unit power typed outside math (`cm^2`) as `cm$^2$`, the form the other items use (D-S2-11)."""
    parts = _MATH.split(statement)
    return "".join(p if i % 2 else _UNIT_POWER.sub(r"\1$^\2$", p) for i, p in enumerate(parts))


@dataclass(frozen=True)
class Term:
    id: str
    he: str
    en: str


@dataclass(frozen=True)
class Persona:
    id: str
    label: str
    grade: int
    track: str
    language: str
    skill_id: str
    opening: dict[str, str]  # {"ref": bank item id} or {"inline": persona item id}


class Curriculum:
    def __init__(self, root: Path, version: str | None = None) -> None:
        self.version = pick_version(root, version)
        self._dir = root / f"v{self.version}"
        doc = _load(self._dir / "glossary.yaml")
        self.terms: dict[str, Term] = {t["id"]: Term(t["id"], t["he"], t["en"]) for t in doc["terms"]}
        self.glossary_entries: dict[str, dict[str, Any]] = {
            t["id"]: dict(t) for t in doc["terms"]
        }  # he_plural, he_forms too

    @cached_property
    def _personas_doc(self) -> list[dict[str, Any]]:
        doc = _load(self._dir / "personas.yaml")
        return list(doc["personas"])

    def persona_turn(self, persona_id: str, seq: int) -> tuple[dict[str, Any], dict[str, Any]] | None:
        """(persona entry, scenario turn) for a student turn seq of a persona, or None."""
        for p in self._personas_doc:
            if p["id"] == persona_id:
                for t in p["scenario"]["turns"]:
                    if int(t["seq"]) == seq:
                        return dict(p), dict(t)
        return None

    @cached_property
    def personas(self) -> dict[str, Persona]:
        return {
            p["id"]: Persona(
                id=p["id"],
                label=p["label"],
                grade=int(p["grade"]),
                track=p["track"],
                language=p["language"],
                skill_id=p["skill_id"],
                opening=dict(p["scenario"]["opening"]),
            )
            for p in self._personas_doc
        }

    @cached_property
    def _bank(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for f in sorted((self._dir / "problems").glob("*.yaml")):
            for item in _load(f)["problems"]:
                out[item["id"]] = item
        return out

    @cached_property
    def bank_items(self) -> list[tuple[str, dict[str, Any]]]:
        """(skill id, item) for every bank item in file order (sorted file names, then list order): the free-try pool and index."""
        out: list[tuple[str, dict[str, Any]]] = []
        for f in sorted((self._dir / "problems").glob("*.yaml")):
            doc = _load(f)
            out += [(str(doc["skill_id"]), dict(item)) for item in doc["problems"]]
        return out

    @cached_property
    def inline_items(self) -> list[tuple[Persona, dict[str, Any]]]:
        """(persona, inline item) in persona file order: grades 7 and 9 have no bank, so these are their only items (D-12)."""
        out: list[tuple[Persona, dict[str, Any]]] = []
        for raw in self._personas_doc:
            persona = self.personas[raw["id"]]
            out += [(persona, dict(it)) for it in raw.get("inline_problems", [])]
        return out

    @cached_property
    def free_try_cues(self) -> dict[str, Any]:
        """The free-try matcher data file (curriculum/<version>/free-try-cues.yaml); validated by amt.freetry.data at startup."""
        return dict(_load(self._dir / "free-try-cues.yaml"))

    @cached_property
    def demo_subset(self) -> dict[str, Any]:
        """demo-subset.yaml: the skills the planner offers per grade (AC-06.4) and `suggested_demo_order`."""
        return dict(_load(self._dir / "demo-subset.yaml"))

    @cached_property
    def _item_skills(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for f in sorted((self._dir / "problems").glob("*.yaml")):
            doc = _load(f)
            for item in doc["problems"]:
                out[item["id"]] = str(doc["skill_id"])
        return out

    def item_skill(self, item_id: str) -> str | None:
        """The skill a bank item belongs to (its problem file), or None for an unknown or persona-inline item."""
        return self._item_skills.get(item_id)

    def item_statement(self, item_id: str, lang: str, persona_id: str | None = None) -> str:
        """Statement of a bank item, or of a persona's inline item (persona items win). Never invented."""
        if persona_id is not None:
            for p in self._personas_doc:
                if p["id"] == persona_id:
                    for it in p.get("inline_problems", []):
                        if it["id"] == item_id:
                            return _units(str(it["statement"][lang]))
        item = self._bank.get(item_id)
        if item is None:
            raise CurriculumError(f"unknown item id: {item_id}")
        return _units(str(item["statement"][lang]))

    def item(self, item_id: str, persona_id: str | None = None) -> dict[str, Any]:
        """A bank item, or a persona's inline item (persona items win), as loaded. Server side only: it holds the answer key."""
        if persona_id is not None:
            for p in self._personas_doc:
                if p["id"] == persona_id:
                    for it in p.get("inline_problems", []):
                        if it["id"] == item_id:
                            return dict(it)
        found = self._bank.get(item_id)
        if found is None:
            raise CurriculumError(f"unknown item id: {item_id}")
        return dict(found)

    @cached_property
    def skills(self) -> dict[str, dict[str, Any]]:
        """Skill-map entries by id (display names, grades, source label) for the teacher view; never student data."""
        doc = _load(self._dir / "skill-map.yaml")
        return {str(sk["id"]): dict(sk) for sk in doc["skills"]}

    @cached_property
    def misconceptions(self) -> dict[str, dict[str, Any]]:
        """Misconception catalog by id (`name_he`, `name_en`, `skill_ids`), the authority for names (teacher view region M)."""
        doc = _load(self._dir / "misconceptions.yaml")
        return {str(m["id"]): dict(m) for m in doc["misconceptions"]}

    @property
    def ladder_version(self) -> str:
        return str(self.ladder.get("ladder_config_version", ""))

    @cached_property
    def artifact_label_map(self) -> dict[str, str]:
        """`result_label_map` of the `artifact_interaction` teacher row (ladder-config `teacher_view_row_types`)."""
        for row in self.ladder.get("teacher_view_row_types", {}).get("rows", []):
            if row.get("type") == "artifact_interaction" and row.get("result_label_map"):
                return {str(k): str(v) for k, v in row["result_label_map"].items()}
        raise CurriculumError("ladder-config has no artifact_interaction result_label_map")

    def persona_opening(self, persona_id: str, lang: str) -> str:
        p = self.personas.get(persona_id)
        if p is None:
            raise CurriculumError(f"unknown persona id: {persona_id}")
        return self.item_statement(p.opening.get("ref") or p.opening["inline"], lang, persona_id)

    @cached_property
    def grades(self) -> list[int]:
        """Grades that have at least one active skill in the skill map (picker options, never hardcoded)."""
        doc = _load(self._dir / "skill-map.yaml")
        found = {int(g) for sk in doc["skills"] if not sk.get("deprecated") for g in sk.get("grades", [])}
        return sorted(found)

    @cached_property
    def tracks(self) -> list[str]:
        """Track keys from ladder-config `tracks` (picker options)."""
        return list(self.ladder["tracks"].keys())

    @cached_property
    def ladder(self) -> dict[str, Any]:
        """The versioned ladder-config document (thresholds, logging allow-list, mastery rules)."""
        return dict(_load(self._dir / "ladder-config.yaml"))

    @cached_property
    def event_allow_list(self) -> dict[str, frozenset[str]]:
        """Event names and their coded field names, from ladder-config `logging.events` (no content fields exist)."""
        return {name: frozenset(fields) for name, fields in self.ladder["logging"]["events"].items()}

    @cached_property
    def transition_reasons(self) -> TriggerReasons:
        """Valid rung_transition trigger ids (ladder-config `transition_reasons`); a config without them is a load error."""
        tr = self.ladder.get("transition_reasons")
        if not tr:
            raise CurriculumError("ladder-config has no transition_reasons")
        return TriggerReasons(tr["student_signal"], tr["engine_derived"].keys())

    @cached_property
    def student_text_signals(self) -> dict[str, Any]:
        """Cue lists and limits for the student-text signal engine (ladder-config `student_text_signals`)."""
        cfg = self.ladder.get("student_text_signals")
        if not cfg:
            raise CurriculumError("ladder-config has no student_text_signals")
        return dict(cfg)

    def min_guided_steps(self, track: str) -> int:
        """Guided steps required before rung 4: the track value, else the default (ladder-config `resolution`)."""
        value = (self.ladder.get("tracks", {}).get(track) or {}).get("min_guided_steps")
        return int(value if value is not None else self.ladder["default"]["min_guided_steps"])

    @property
    def counted_problem_roles(self) -> frozenset[str]:
        """Roles of closed problems that count for mastery (ladder-config `mastery.counts_problem_roles`)."""
        return frozenset(self.ladder["mastery"]["counts_problem_roles"])

    def term(self, term_id: str, lang: str) -> str:
        t = self.terms.get(term_id)
        if t is None:
            raise CurriculumError(f"unknown glossary term id: {term_id}")  # never invent a term inline
        return t.he if lang == "he" else _display(t.en)

    def problem_statement(self, skill_id: str, problem_id: str, lang: str) -> str:
        doc = _load(self._dir / "problems" / f"{skill_id}.yaml")
        for p in doc["problems"]:
            if p["id"] == problem_id:
                return _units(str(p["statement"][lang]))
        raise CurriculumError(f"unknown problem id: {problem_id}")
