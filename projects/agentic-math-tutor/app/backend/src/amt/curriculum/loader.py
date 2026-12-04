"""Read-only curriculum access (ADR-0004): glossary and problem bank loaded from versioned YAML at startup.

Full schema and cross-file validation belong to the curriculum slice; this loader only fails loudly on missing files.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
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


class Curriculum:
    def __init__(self, root: Path, version: str | None = None) -> None:
        self.version = pick_version(root, version)
        self._dir = root / f"v{self.version}"
        doc = _load(self._dir / "glossary.yaml")
        self.terms: dict[str, Term] = {t["id"]: Term(t["id"], t["he"], t["en"]) for t in doc["terms"]}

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
