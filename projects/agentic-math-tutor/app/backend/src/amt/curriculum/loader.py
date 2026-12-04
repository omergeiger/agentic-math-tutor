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

    @cached_property
    def _personas_doc(self) -> list[dict[str, Any]]:
        doc = _load(self._dir / "personas.yaml")
        return list(doc["personas"])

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

    def item_statement(self, item_id: str, lang: str, persona_id: str | None = None) -> str:
        """Statement of a bank item, or of a persona's inline item (persona items win). Never invented."""
        if persona_id is not None:
            for p in self._personas_doc:
                if p["id"] == persona_id:
                    for it in p.get("inline_problems", []):
                        if it["id"] == item_id:
                            return str(it["statement"][lang])
        item = self._bank.get(item_id)
        if item is None:
            raise CurriculumError(f"unknown item id: {item_id}")
        return str(item["statement"][lang])

    def persona_opening(self, persona_id: str, lang: str) -> str:
        p = self.personas.get(persona_id)
        if p is None:
            raise CurriculumError(f"unknown persona id: {persona_id}")
        return self.item_statement(p.opening.get("ref") or p.opening["inline"], lang, persona_id)

    @cached_property
    def event_allow_list(self) -> dict[str, frozenset[str]]:
        """Event names and their coded field names, from ladder-config `logging.events` (no content fields exist)."""
        doc = _load(self._dir / "ladder-config.yaml")
        return {name: frozenset(fields) for name, fields in doc["logging"]["events"].items()}

    def term(self, term_id: str, lang: str) -> str:
        t = self.terms.get(term_id)
        if t is None:
            raise CurriculumError(f"unknown glossary term id: {term_id}")  # never invent a term inline
        return t.he if lang == "he" else t.en

    def problem_statement(self, skill_id: str, problem_id: str, lang: str) -> str:
        doc = _load(self._dir / "problems" / f"{skill_id}.yaml")
        for p in doc["problems"]:
            if p["id"] == problem_id:
                return str(p["statement"][lang])
        raise CurriculumError(f"unknown problem id: {problem_id}")
