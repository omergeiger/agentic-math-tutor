"""Answer checking: the bank's deterministic comparison first, SymPy for equivalent forms. Never the LLM (ladder doc, D-S6).

SymPy only ever sees a string that passed a strict allow-list (digits, `+ - * / ^ ( ) .`, the letters x and y), so student text
is never evaluated as code: no names, no calls, no attributes can get through.
"""

from __future__ import annotations

import re

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from amt.freetry.matcher import answers_equal

_SAFE = re.compile(r"^[0-9xy+\-*/^().\s]{1,40}$")
_EXPONENT_OK = re.compile(
    r"\^\s*-?\d(?![\d.^])"
)  # every `^` must be followed by ONE digit: no tower such as 9^9^9^9
_LONG_NUMBER = re.compile(r"\d{7,}")
_TRANSFORMS = (*standard_transformations, implicit_multiplication_application)
_NAMES = {"x": sympy.Symbol("x"), "y": sympy.Symbol("y")}
SYMPY_TYPES = frozenset({"number", "expression"})


def _expr(text: str) -> sympy.Expr | None:
    t = re.sub(r"^[xy]\s*=\s*", "", text.strip().replace("−", "-")) if text.count("=") <= 1 else ""
    if not t or not _SAFE.match(t) or "**" in t or _LONG_NUMBER.search(t):
        return None
    if any(not _EXPONENT_OK.match(t[i:]) for i, ch in enumerate(t) if ch == "^"):
        return None
    try:
        out = parse_expr(t.replace("^", "**"), local_dict=dict(_NAMES), transformations=_TRANSFORMS)
    except Exception:  # noqa: BLE001 - any parse failure means "not an equivalent form", never an error to the student
        return None
    return out if isinstance(out, sympy.Expr) else None


def sympy_equivalent(expected: str, given: str) -> bool:
    a, b = _expr(expected), _expr(given)
    if a is None or b is None:
        return False
    try:
        return bool(sympy.simplify(a - b) == 0)
    except Exception:  # noqa: BLE001
        return False


def check_answer(answer_type: str, expected: str, given: str) -> bool:
    """The one verdict used by the free-try planner and the live tutor."""
    if answers_equal(answer_type, expected, given):
        return True
    return answer_type in SYMPY_TYPES and sympy_equivalent(expected, given)
