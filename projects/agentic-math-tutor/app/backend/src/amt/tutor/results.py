"""Single result-normalization boundary (ladder doc v0.6 section 6b, D-S5-03).

One canonical outcome vocabulary: correct | incorrect | partial | none (the artifact vocabulary). Script and persona words map
onto it here and nowhere else; the engine reasons only on the canonical value. Ids and coded values only, no content.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

CORRECT = "correct"
INCORRECT = "incorrect"
PARTIAL = "partial"
NONE = "none"

CANONICAL = frozenset({CORRECT, INCORRECT, PARTIAL, NONE})
_ALIASES = {
    "pass": CORRECT,  # check_question.result
    "success": CORRECT,  # followup_result.result
    "fail": INCORRECT,  # check_question / followup_result
}
# Non-final outcomes: partial and none fire nothing and never decide the state-3 exit (6b).
NON_FINAL = frozenset({PARTIAL, NONE})


def normalize_result(raw: object) -> str:
    """Map any logged or scripted result word to the canonical outcome. A missing value is `none`; an unknown word is a
    script bug and raises, so it cannot silently count as right or wrong."""
    if raw is None:
        return NONE
    if not isinstance(raw, str):
        raise ValueError("result must be a string")
    word = raw.strip().lower()
    if word in CANONICAL:
        return word
    if word in _ALIASES:
        return _ALIASES[word]
    raise ValueError("unknown result value")  # never echo the word: no content in errors (minors-privacy)


def check_results(events: Iterable[dict[str, Any]]) -> list[str]:
    """Normalize the `result` of every event that carries one, before anything is mutated. Raises ValueError (content-free)."""
    return [normalize_result(e["result"]) for e in events if "result" in e]


def is_wrong(raw: object) -> bool:
    """Wrong for wrong_streak and check_wrong_first_answer: exactly the canonical `incorrect`."""
    return normalize_result(raw) == INCORRECT


def is_non_final(raw: object) -> bool:
    return normalize_result(raw) in NON_FINAL


__all__ = ["CANONICAL", "check_results", "NON_FINAL", "is_non_final", "is_wrong", "normalize_result"]
