"""Slice 1 terminology and no-hardcoded-curriculum checks (loop-plugin:hebrew-math-rtl, gate items G5 and G6).

Run: uv run --project app/backend pytest -c app/backend/pyproject.toml tests/terminology
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from amt.config import load_config
from amt.curriculum.loader import Curriculum
from amt.llm.mock import MockProvider

ROOT = Path(__file__).resolve().parents[2]
HEB = re.compile(r"[֐-׿][֐-׿\"'\-]*")
# Hebrew math vocabulary that is NOT in the v0.4 glossary but appears in student-facing text (reported, see report D-S1-03).
KNOWN_UNLISTED_MATH_WORDS = {"אגפים", "לבודד", "מחסרים"}


def _cur() -> Curriculum:
    return Curriculum(ROOT / "curriculum", "0.4")  # pinned: v0.5 is being authored in parallel


def test_glossary_is_v04_168_terms_all_unverified() -> None:
    doc = yaml.safe_load((ROOT / "curriculum" / "v0.4" / "glossary.yaml").read_text(encoding="utf-8"))
    assert len(doc["terms"]) == 168
    assert sum(1 for t in doc["terms"] if t["verified"]) == 0  # agents never flip verified


def test_every_term_placeholder_in_scripts_and_ui_resolves() -> None:
    cur = _cur()
    text = (ROOT / "app" / "backend" / "data" / "mock_replies.yaml").read_text(encoding="utf-8")
    for tid in re.findall(r"\{term:([a-z0-9-]+)\}", text):
        assert tid in cur.terms
    for lang in ("he", "en"):
        ui_doc = json.loads((ROOT / "app" / "frontend" / "src" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        ui = " ".join(v for k, v in ui_doc.items() if not k.startswith("_"))
        for tid in re.findall(r"\{term:([a-z0-9-]+)\}", ui):
            assert tid in cur.terms


def test_forbidden_variants_never_shown() -> None:
    cur_doc = yaml.safe_load((ROOT / "curriculum" / "v0.4" / "glossary.yaml").read_text(encoding="utf-8"))
    forb = [v for t in cur_doc["terms"] for v in (t.get("forbidden_variants") or [])]
    shown = " ".join(
        [
            (ROOT / "app" / "backend" / "data" / "mock_replies.yaml").read_text(encoding="utf-8"),
            (ROOT / "app" / "frontend" / "src" / "i18n" / "he.json").read_text(encoding="utf-8"),
        ]
    )
    assert not [v for v in forb if v in shown]  # list is empty in v0.4: vacuous, recorded as a gap in the report


def test_rendered_hebrew_math_vocabulary_is_in_glossary_or_reported() -> None:
    cur = _cur()
    p = MockProvider(cur, ROOT / "app" / "backend" / "data" / "mock_replies.yaml", 0)
    rendered = [p.opening("he")] + [p.reply(i, "he") for i in range(4)]
    glossary_text = " ".join(t.he for t in cur.terms.values())
    words = set()
    for s in rendered:
        s = re.sub(r"\$\$.*?\$\$|\$.*?\$", " ", s, flags=re.S)
        words |= set(HEB.findall(s))
    # Hebrew prefixes (ה, ל, ו, ...) attach to words, so match by substring on the stem
    unlisted_math = {k for k in KNOWN_UNLISTED_MATH_WORDS if any(k.lstrip("הלוב") in w or k in w for w in words)}
    # the mechanism works for terms: those from the glossary are present verbatim
    assert "אי-שוויון" in rendered[0] and "ציר המספרים" in rendered[0]
    assert "ציר המספרים" in glossary_text
    # DEFECT D-S1-03: math words typed inline, not in the glossary
    assert unlisted_math == KNOWN_UNLISTED_MATH_WORDS, f"scripts changed, re-audit: {unlisted_math}"
    assert not any(w in glossary_text for w in unlisted_math)


def test_no_curriculum_hardcoded_in_backend_or_frontend_code() -> None:
    """G5 grep check: no Hebrew math term literal and no problem statement in code (UI chrome strings live in i18n JSON)."""
    cur = _cur()
    hebrew_terms = {t.he for t in cur.terms.values()}
    offenders: list[str] = []
    for base in (ROOT / "app" / "backend" / "src", ROOT / "app" / "frontend" / "src"):
        for f in base.rglob("*"):
            if f.suffix not in {".py", ".ts", ".tsx"} or f.name == "terms.generated.ts":
                continue
            txt = f.read_text(encoding="utf-8")
            for term in hebrew_terms:
                if term in txt:
                    offenders.append(f"{f.name}:{term}")
    assert offenders == [], offenders
    for f in (ROOT / "app" / "backend" / "src").rglob("*.py"):
        assert "3x + 2" not in f.read_text(encoding="utf-8")


def test_generated_terms_table_matches_glossary() -> None:
    gen = (ROOT / "app" / "frontend" / "src" / "i18n" / "terms.generated.ts").read_text(encoding="utf-8")
    for t in _cur().terms.values():
        assert json.dumps(t.he, ensure_ascii=False)[1:-1] in gen and t.id in gen, t.id
