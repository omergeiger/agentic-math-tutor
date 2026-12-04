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
    events: list[dict[str, Any]] = field(default_factory=list)
