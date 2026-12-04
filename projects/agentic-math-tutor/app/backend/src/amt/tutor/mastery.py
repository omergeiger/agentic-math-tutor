"""Mastery input: which closed problems count (ladder-config `mastery.counts_problem_roles`, D-S2-03 consequence).

A problem closed while a worked-example follow-up was failing is the follow-up (a check item), not a main problem, so it must
not be scored. The role is kept in the session state, not in the event record, because the event allow-list has no role field.
"""

from __future__ import annotations

from collections.abc import Collection

from amt.tutor.state import TutorState

MAIN = "main"
CHECK = "check"


def counted_closed_problems(state: TutorState, roles: Collection[str]) -> list[dict[str, str]]:
    """Closed problems whose role counts for mastery, in the order they closed."""
    return [p for p in state.closed_problems if p["role"] in roles]
