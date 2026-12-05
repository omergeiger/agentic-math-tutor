"""Per-session tutor state: ladder position and the coded event record. No message text is ever stored here."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

LADDER = "ladder"
WORKED_EXAMPLE = "worked_example"  # D4 mode


@dataclass
class SignalCounters:
    """Per-problem counters (scope in ladder-config). Counts only: nothing here can hold text."""

    wrong_streak: int = 0
    help_request: int = 0
    negative_reply: int = 0
    long_pause: int = 0
    pause_registered: bool = False  # one long_pause per pause, however long
    long_pause_on_step: bool = False  # a long_pause was registered on this step
    aided_on_step: bool = False  # a help_request or negative_reply since the step was posed
    other_signal_on_step: bool = False  # a signal of another id with counter >= 1 on this step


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
    thresholds: dict[str, int] = field(
        default_factory=dict
    )  # session overrides of ladder-config thresholds (D-G44-07); empty means the defaults apply
    returned_at: int | None = None  # len(closed_problems) when worked-example mode returned to the ladder
    restart_used: bool = False  # the one allowed restart_after_return has been spent
    closed_problems: list[dict[str, str]] = field(
        default_factory=list
    )  # {"outcome", "role"}; never message content
    signals: SignalCounters = field(default_factory=SignalCounters)
    events: list[dict[str, Any]] = field(default_factory=list)
