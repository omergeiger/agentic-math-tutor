"""Per-session tutor state: ladder position and the coded event record. No message text is ever stored here."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

LADDER = "ladder"
WORKED_EXAMPLE = "worked_example"  # D4 mode


@dataclass
class TutorState:
    rung: int = 1
    mode: str = LADDER
    cursor: int = 1  # next scenario turn to serve (1-based)
    check_pending: bool = False  # D9 3b: a check question was posed and its result has not been seen yet
    problem_seq: int = 1
    grade: int = 0
    track: str = ""
    problem_open: bool = False  # a problem_started was logged and its problem_closed has not been yet
    followup_pending: bool = (
        False  # a D4 follow-up failed and its close (via the normal ladder) is still to come
    )
    after_solution: bool = (
        False  # a full solution was just given: logged rung is 3 (3b) until the check is answered
    )
    closed_problems: list[dict[str, str]] = field(
        default_factory=list
    )  # {"outcome", "role"}; never message content
    events: list[dict[str, Any]] = field(default_factory=list)
