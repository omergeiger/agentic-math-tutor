"""Pure text helpers of the free-try matcher (docs/pedagogy/free-try-matcher.md sections 3 and 4).

Normalization, math-span extraction, canonical math strings and the shape tests. No clock, no random, no I/O, no model, no
algebra: two spans are equal only when their canonical strings are equal. The typed text lives only in the local variables of
the caller; nothing here keeps, logs or returns it beyond the parsed form the matcher needs for one turn (minors-privacy 1, 6).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

_NIQQUD = re.compile("[֑-ׇ]")
_DOLLAR = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.S)
_TRAILING = ",.;:!?"
_RUN_TOKEN = re.compile(r"(?:[0-9a-z+*/^()=<>.,%{}-]|\\[a-z]+)+")
_OPCHARS = frozenset("+-*/^=<>()%.,")
_STRONG = frozenset("+*/^=<>%")
_RELATION = re.compile(r"<=|>=|!=|<|>|=")
_LONE_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_MACROS = {
    "geq": ">=",
    "ge": ">=",
    "leq": "<=",
    "le": "<=",
    "neq": "!=",
    "ne": "!=",
    "cdot": "*",
    "times": "*",
    "div": "/",
    "sqrt": "sqrt",
    "pi": "pi",
}
_ALLOWED_LETTERS = re.compile(r"sqrt|pi|[xy]|\\[a-z]+")


@dataclass(frozen=True)
class Parsed:
    """One turn after normalization: cue tokens (math masked) and the canonical math spans. No raw text."""

    words: tuple[str, ...]
    spans: tuple[str, ...]


def normalize_text(text: str, max_chars: int, operators: Mapping[str, str]) -> tuple[str, bool]:
    """Cut to `max_chars` FIRST (cost cap and privacy), then NFKC, trim, no niqqud, lowercase, ASCII digits, unified operators.
    Returns the normalized text and whether it was cut."""
    truncated = len(text) > max_chars
    t = unicodedata.normalize("NFKC", text[:max_chars]).strip()
    t = _NIQQUD.sub("", t).lower()
    t = "".join(str(unicodedata.decimal(c)) if c.isdigit() and not c.isascii() else c for c in t)
    for src, dst in operators.items():
        t = t.replace(src, dst)
    return re.sub(r"\s+", " ", t), truncated


def _mathy(token: str) -> bool:
    core = token.rstrip(_TRAILING)
    if not core or not _RUN_TOKEN.fullmatch(core):
        return False
    if any(c.isdigit() for c in core) or any(c in _STRONG for c in core) or core.startswith("\\"):
        return True
    return all(c in _OPCHARS for c in core) or core in ("x", "y")


def _valid_run(run: str) -> bool:
    letters = re.sub(r"[^a-z\\]+", " ", run).split()
    if any(not _ALLOWED_LETTERS.fullmatch(w) for w in letters):
        return False  # a word such as "minute" in "5-minute" makes it a word, not math
    has_operand = any(c.isdigit() for c in run) or bool(re.search(r"(?<![a-z])[xy](?![a-z])", run))
    has_operator = any(c in "+-*/^=<>%" for c in run) or "\\" in run
    return has_operand and has_operator and not _LONE_NUMBER.fullmatch(canonical(run))


def parse(norm: str) -> Parsed:
    """Extract `$...$` spans and bare math runs, mask them, and tokenize the rest for cue matching."""
    raw_spans: list[str] = []

    def take(m: re.Match[str]) -> str:
        raw = (m.group(1) or m.group(2)).strip()
        if not _LONE_NUMBER.fullmatch(
            canonical(raw)
        ):  # a lone number is not a span (the client sends `2` as `$2$`)
            raw_spans.append(raw)
        return " "

    rest = _DOLLAR.sub(take, norm)
    words: list[str] = []
    run: list[str] = []

    def flush() -> None:
        if not run:
            return
        joined = " ".join(run)
        if _valid_run(joined):
            raw_spans.append(joined)
        else:
            words.extend(w for w in (t.rstrip(_TRAILING) for t in run) if w)
        run.clear()

    for tok in rest.split():
        if _mathy(tok):
            run.append(tok)
        else:
            flush()
            core = tok.rstrip(_TRAILING)
            if core:
                words.append(core)
    flush()
    spans = tuple(c for c in (canonical(s) for s in raw_spans) if c)
    return Parsed(tuple(words), spans)


def canonical(raw: str) -> str:
    """Canonical string of a math span (section 4): spaces removed, implicit multiplication explicit, operators and LaTeX
    macros unified, relations as `= < > <= >=`, a trailing period or comma dropped. String form only, never algebra."""
    s = raw.strip().lower().rstrip(_TRAILING + " ")
    s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
    s = re.sub(r"\\(?:left|right|,|;|!|:|\s)", "", s).replace("\\%", "%")
    s = re.sub(r"\\([a-z]+)", lambda m: _MACROS.get(m.group(1), m.group(1)), s)
    s = re.sub(r"sqrt\{([^{}]*)\}", r"sqrt(\1)", s)
    s = re.sub(r"sqrt(\d+(?:\.\d+)?)", r"sqrt(\1)", s)
    s = re.sub(
        r"\^\{([^{}]*)\}", lambda m: "^" + (m.group(1) if len(m.group(1)) == 1 else f"({m.group(1)})"), s
    )
    s = re.sub(r"\s+", "", s)
    s = s.replace("==", "=").replace("=<", "<=").replace("=>", ">=")
    s = re.sub(r"(?<=\d)(?=[a-z(])", "*", s)
    s = re.sub(r"(?<=\))(?=[\da-z(])", "*", s)
    s = re.sub(r"(?<=[xy])(?=[xy(])", "*", s)
    s = s.replace("{", "(").replace("}", ")")
    return s.rstrip(_TRAILING)


def statement_spans(statement: str, operators: Mapping[str, str]) -> frozenset[str]:
    """Canonical `$...$` spans of a bank or inline statement (the exact-problem index and the restatement test)."""
    norm = unicodedata.normalize("NFKC", statement)
    for src, dst in operators.items():
        norm = norm.replace(src, dst)
    out = {canonical((m.group(1) or m.group(2)).strip()) for m in _DOLLAR.finditer(norm)}
    return frozenset(c for c in out if c)


# ---- shapes (O-9: one small function per shape over a canonical string) ------------------------------------------------
def _letters(c: str) -> set[str]:
    return set(re.findall(r"[a-z]", re.sub(r"sqrt|pi", "", c)))


def _relations(c: str) -> list[str]:
    return _RELATION.findall(c)


def _inequality_one_var(c: str) -> bool:
    rel = _relations(c)
    return len(rel) == 1 and rel[0] in ("<", ">", "<=", ">=") and _letters(c) == {"x"} and "^" not in c


def _linear_equation_one_var(c: str) -> bool:
    if _relations(c) != ["="] or _letters(c) != {"x"} or "^" in c or "x*x" in c:
        return False
    return not re.search(r"sqrt\([^)]*x|/x|/\([^)]*x", c)


def _line_function_form(c: str) -> bool:
    return (
        re.fullmatch(r"y=.*x.*", c) is not None
        and _letters(c) <= {"x", "y"}
        and "^" not in c
        and _relations(c) == ["="]
    )


def _quadratic_form(c: str) -> bool:
    return "x^2" in c and _relations(c) == ["="]


def _square_root_expression(c: str) -> bool:
    return re.search(r"sqrt\(\d+(?:\.\d+)?(?:[+\-*/]\d+(?:\.\d+)?)*\)", c) is not None


def _percent_expression(c: str) -> bool:
    return re.search(r"\d%|%\d", c) is not None


def _bracket_expansion(c: str) -> bool:
    return (
        not _relations(c)
        and _letters(c) == {"x"}
        and re.search(r"(?:\d\*|[+\-])\([^()]*x[^()]*\)", c) is not None
    )


def _signed_integer_arithmetic(c: str) -> bool:
    return (
        re.fullmatch(r"[\d+\-()]+", c) is not None
        and all(len(n) <= 3 for n in re.findall(r"\d+", c))
        and any(m in c for m in ("(-", "--", "+-"))
    )


def _pure_arithmetic(c: str) -> bool:
    return re.fullmatch(r"[\d+\-*/().]+", c) is not None and not _signed_integer_arithmetic(c)


SHAPE_TESTS: dict[str, Callable[[str], bool]] = {
    "inequality_one_var": _inequality_one_var,
    "linear_equation_one_var": _linear_equation_one_var,
    "line_function_form": _line_function_form,
    "quadratic_form": _quadratic_form,
    "square_root_expression": _square_root_expression,
    "percent_expression": _percent_expression,
    "bracket_expansion": _bracket_expansion,
    "signed_integer_arithmetic": _signed_integer_arithmetic,
    "pure_arithmetic": _pure_arithmetic,
}


def system_two_relations(spans: Sequence[str]) -> bool:
    """Two or more `=` relations over the whole message (spans, or one span split on `;` `,` `(`) with both x and y."""
    pieces = [p for s in spans for p in re.split(r"[;,]", s)]
    eqs = sum(1 for p in pieces if _relations(p) == ["="])
    letters: set[str] = set()
    for s in spans:
        letters |= _letters(s)
    return eqs >= 2 and {"x", "y"} <= letters


def shapes_hit(spans: Sequence[str], shape_ids: Sequence[str]) -> set[str]:
    """The ids (among `shape_ids`) that at least one span satisfies; `system_two_relations` reads the message-level spans."""
    hit: set[str] = set()
    for sid in shape_ids:
        if sid == "system_two_relations":
            if system_two_relations(spans):
                hit.add(sid)
        elif any(SHAPE_TESTS[sid](s) for s in spans):
            hit.add(sid)
    return hit


def shape_ids_known() -> frozenset[str]:
    return frozenset({*SHAPE_TESTS, "system_two_relations"})


def operators_of(cues: Mapping[str, Any]) -> dict[str, str]:
    """`input.normalize_extra` -> map_operators (data file); empty when absent."""
    for step in cues["input"]["normalize_extra"]:
        if isinstance(step, dict) and "map_operators" in step:
            return {str(k): str(v) for k, v in step["map_operators"].items()}
    return {}
