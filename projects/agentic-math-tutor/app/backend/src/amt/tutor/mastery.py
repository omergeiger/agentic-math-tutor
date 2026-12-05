"""Mastery input: which closed problems count (ladder-config `mastery.counts_problem_roles`, D-S2-03 consequence).

A problem closed while a worked-example follow-up was failing is the follow-up (a check item), not a main problem, so it must
not be scored. The role is kept in the session state, not in the event record, because the event allow-list has no role field.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from amt.tutor.state import TutorState

MAIN = "main"
CHECK = "check"


def counted_closed_problems(state: TutorState, roles: Collection[str]) -> list[dict[str, str]]:
    """Closed problems whose role counts for mastery, in the order they closed."""
    return [p for p in state.closed_problems if p["role"] in roles]


def mastery_state(outcomes: Sequence[str], not_secured: bool, cfg: Mapping[str, Any]) -> str:
    """One text state per skill from the main problems' outcomes only (ladder-config `mastery`: window, scores, thresholds).

    `outcomes` are the `main` problem outcomes in closing order. No score or percentage leaves this function (teacher view
    rule 5). Precedence, first match wins (D-S11-04): not_secured (a flagged close of the skill, any role, with no later main
    `solved_alone`), new (no main problem closed), struggling (window mean <= `struggling_at`), mastered (window mean >=
    `mastered_at` and at least `min_problems_for_mastered` main closes), in_progress. `not_secured` is checked first so a skill
    flagged by a non-main close never reads `new`; struggling and mastered cannot both match.
    """
    if not_secured:
        return str(cfg["skill_not_secured_cap"])
    if not outcomes:
        return "new"
    scores = cfg["scores"]
    window = list(outcomes)[-int(cfg["window"]) :]
    avg = sum(float(scores.get(o, 0.0)) for o in window) / len(window)
    if avg <= float(cfg["struggling_at"]):
        return "struggling"
    if len(outcomes) >= int(cfg["min_problems_for_mastered"]) and avg >= float(cfg["mastered_at"]):
        return "mastered"
    return "in_progress"
