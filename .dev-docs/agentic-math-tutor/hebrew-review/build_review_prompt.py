#!/usr/bin/env python3
"""Build a self-contained Hebrew review prompt for an independent AI reviewer.

Collects every Hebrew string the tutor shows or relies on (curriculum v0.9, UI string table,
mock tutor replies, teacher strings) and appends it to the instructions in instructions.md.

Run from anywhere:  .venv/bin/python .dev-docs/agentic-math-tutor/hebrew-review/build_review_prompt.py
Output: hebrew-review-prompt.md next to this script (regenerate after the curriculum changes).
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROJ = REPO / "projects" / "agentic-math-tutor"
CUR = PROJ / "curriculum" / "v0.9"
HEB = re.compile(r"[֐-׿]")


def has_he(s) -> bool:
    return isinstance(s, str) and bool(HEB.search(s))


def one_line(s: str) -> str:
    return " ".join(str(s).split())


def walk(obj, path=""):
    """Yield (path, he, en) for Hebrew strings; a dict with he/en (or x_he/x_en) yields one paired row."""
    if isinstance(obj, dict):
        done = set()
        for k, v in obj.items():
            if not isinstance(k, str):
                continue
            # paired fields: he/en, name_he/name_en, utterance_he/utterance_en ...
            if k == "he" or k.endswith("_he"):
                en_key = "en" if k == "he" else k[:-3] + "_en"
                if has_he(v):
                    yield (f"{path}.{k}" if path else k), one_line(v), one_line(obj.get(en_key) or "")
                    done.update({k, en_key})
                elif isinstance(v, list) and any(has_he(x) for x in v):
                    he_items = " | ".join(one_line(x) for x in v if isinstance(x, str))
                    en_v = obj.get(en_key)
                    en_items = " | ".join(one_line(x) for x in en_v) if isinstance(en_v, list) else ""
                    yield (f"{path}.{k}" if path else k), he_items, en_items
                    done.update({k, en_key})
        for k, v in obj.items():
            if k in done:
                continue
            yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        if obj and all(isinstance(x, str) for x in obj) and any(has_he(x) for x in obj):
            yield path, " | ".join(one_line(x) for x in obj), ""
            return
        for i, v in enumerate(obj):
            label = v.get("id") if isinstance(v, dict) and isinstance(v.get("id"), str) else str(i)
            yield from walk(v, f"{path}[{label}]")
    elif has_he(obj):
        yield path, one_line(obj), ""


def load(p: Path):
    text = p.read_text(encoding="utf-8")
    return json.loads(text) if p.suffix == ".json" else yaml.safe_load(text)


def header_comments(p: Path) -> str:
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            out.append(line)
        elif line.strip():
            break
    return "\n".join(out)


def section_generic(title: str, p: Path, note: str = "") -> str:
    rows = list(walk(load(p)))
    rel = p.relative_to(PROJ)
    lines = [f"### {title}", f"Source: `{rel}` ({len(rows)} Hebrew entries)."]
    if note:
        lines.append(note)
    lines += ["", "```text"]
    for path, he, en in rows:
        lines.append(f"[{rel.name}:{path}] HE: {he}")
        if en:
            lines.append(f"    EN: {en}")
    lines.append("```")
    return "\n".join(lines)


def section_glossary() -> str:
    p = CUR / "glossary.yaml"
    terms = load(p)["terms"]
    lines = [
        "### B. Glossary (the canonical Hebrew math vocabulary)",
        f"Source: `curriculum/v0.9/glossary.yaml` ({len(terms)} terms, all verified: false). "
        "Every `{term:<id>}` placeholder in other sections is replaced at runtime by the `he` of that id.",
        "",
        "Author's header notes, including the authors' own list of doubts:",
        "```text",
        header_comments(p),
        "```",
        "",
        "Format: `id | he | he_plural | he_forms | en | grades | notes`",
        "```text",
    ]
    for t in terms:
        forms = ", ".join(t.get("he_forms") or [])
        lines.append(
            f"{t['id']} | {t.get('he','')} | {t.get('he_plural','') or ''} | {forms} | {t.get('en','')} | "
            f"{','.join(str(g) for g in t.get('grades', []))} | {one_line(t.get('notes','') or '')}"
        )
    lines.append("```")
    return "\n".join(lines)


def section_ui() -> str:
    i18n = PROJ / "app" / "frontend" / "src" / "i18n"
    he = load(i18n / "he.json")
    en = load(i18n / "en.json")
    meta = load(i18n / "strings.meta.json").get("keys", {})
    lines = [
        "### A. App interface strings (student and teacher screens)",
        "Source: `app/frontend/src/i18n/he.json` with `en.json` alongside. `status: human` means the human already "
        "confirmed the Hebrew; still flag a real error there, but expect few. `{name}` are runtime variables; "
        "`{term:id}` are glossary placeholders.",
        "",
        "```text",
    ]
    for k, v in he.items():
        if k.startswith("_") or not has_he(v):
            continue
        status = "human" if meta.get(k, {}).get("he") == "human" else "unverified"
        ref = one_line(meta.get(k, {}).get("ref", ""))
        lines.append(f"[he.json:{k}] ({status}) HE: {one_line(v)}")
        if isinstance(en.get(k), str):
            lines.append(f"    EN: {one_line(en[k])}")
        if ref:
            lines.append(f"    NOTE: {ref}")
    lines.append("```")
    return "\n".join(lines)


def main() -> None:
    parts = [(HERE / "instructions.md").read_text(encoding="utf-8").replace("{{DATE}}", date.today().isoformat())]
    parts.append("\n---\n\n## Material to review\n")
    parts.append(section_ui())
    parts.append(section_generic("A2. Teacher-view strings", PROJ / "app" / "backend" / "data" / "teacher_strings.yaml"))
    parts.append(section_glossary())
    parts.append(section_generic(
        "C. Tutor replies (scripted mock tutor, the text a student actually reads)",
        PROJ / "app" / "backend" / "data" / "mock_replies.yaml",
        "Placeholders: `{term:id}` = glossary term, `{problem}` / `{item:id}` = a problem statement from section D. "
        "A Hebrew prefix may be glued to a placeholder (ה{term:sign}).",
    ))
    for p in sorted((CUR / "problems").glob("*.yaml")):
        parts.append(section_generic(f"D. Problem bank: {p.stem}", p))
    parts.append(section_generic("E. Skill map (skill and topic names)", CUR / "skill-map.yaml"))
    parts.append(section_generic(
        "F. Misconception names (shown to teachers)", CUR / "misconceptions.yaml"))
    parts.append(section_generic(
        "G. Student-signal cue lists (phrases a student might type; the app matches them)",
        CUR / "ladder-config.yaml",
        "These are NOT shown to students. Review them as: would an Israeli 13-14 year old actually type this? "
        "What common phrasings are missing?",
    ))
    parts.append(section_generic(
        "H. Free-try request phrases", CUR / "free-try-cues.yaml",
        "Same review angle as G: realistic teen phrasings, gaps.",
    ))
    parts.append(section_generic(
        "I. Synthetic student personas (inline problems and student lines)", CUR / "personas.yaml",
        "Student lines (utterance_he) should sound like a real Israeli 8th grader typing in chat.",
    ))
    parts.append("\n---\n\nEnd of material. Now produce the report exactly in the format given in \"Output format\".\n")
    out = HERE / "hebrew-review-prompt.md"
    out.write_text("\n\n".join(parts), encoding="utf-8")
    print(f"{out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
