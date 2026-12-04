"""Session-scoped tutor events (ladder-config `logging`): event name plus coded fields, never message content.

The allow-list of names and fields comes from the curriculum's ladder-config.yaml. On top of it every value must be a number,
a boolean, null or a short coded token (letters, digits, `_ - . :`), so a free-text value cannot be stored even by mistake
(minors-privacy rules 1 and 6). Events live in the session object and vanish when it ends.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from typing import Any

MAX_EVENTS_PER_SESSION = 500
_TOKEN = re.compile(r"^[A-Za-z0-9_.:-]{0,64}$")
_ALIASES = {
    "trigger_signal_ids_include": "trigger_signal_ids"
}  # persona assertion wording -> logged field name

PROBLEM_ROLES = frozenset({"main", "check", "stepping_stone"})  # ladder-config problem_roles.values

Event = dict[str, Any]


class EventError(ValueError):
    """An event name, field or value is outside the allow-list. Messages never include the offending value."""


def _coded(value: Any) -> bool:
    if value is None or isinstance(value, bool | int | float):
        return True
    if isinstance(value, str):
        return bool(_TOKEN.match(value))
    if isinstance(value, list | tuple):
        return all(isinstance(v, str | int) and _coded(v) for v in value)
    return False


class TriggerReasons:
    """Ids allowed in `rung_transition.trigger_signal_ids` (ladder-config `transition_reasons`, D-S2-14)."""

    def __init__(self, student_signals: Collection[str], engine_derived: Collection[str]) -> None:
        self.student_signals = frozenset(student_signals)
        self.engine_derived = frozenset(engine_derived)

    def validate(self, triggers: Any) -> None:
        """Non-empty list of known ids: one engine-derived id alone, or one or more student signal ids."""
        if not isinstance(triggers, list | tuple) or not triggers:
            raise EventError("rung_transition needs at least one trigger id")
        known = self.student_signals | self.engine_derived
        if any(not isinstance(t, str) or t not in known for t in triggers):
            raise EventError("rung_transition trigger id is not a transition reason")  # never echo the value
        if any(t in self.engine_derived for t in triggers) and (
            len(triggers) != 1 or triggers[0] not in self.engine_derived
        ):
            raise EventError("an engine-derived trigger id stands alone")


def make_event(
    allow: Mapping[str, frozenset[str]],
    name: str,
    fields: Mapping[str, Any],
    reasons: TriggerReasons | None = None,
) -> Event:
    if name not in allow:
        raise EventError(f"event not in the allow-list: {name}")
    out: Event = {}
    for key, value in fields.items():
        key = _ALIASES.get(key, key)
        if key not in allow[name]:
            raise EventError(f"field {key} not allowed on event {name}")
        if not _coded(value):
            raise EventError(f"field {key} on event {name} is not a coded value")
        out[key] = list(value) if isinstance(value, tuple) else value
    if name == "rung_transition" and reasons is not None:
        reasons.validate(out.get("trigger_signal_ids"))
    if name == "problem_closed" and "role" in allow[name] and out.get("role") not in PROBLEM_ROLES:
        raise EventError("problem_closed needs a role")  # problem_roles.default_for_unlabelled: error
    return {"event": name, **out}


def record(events: list[Event], event: Event) -> None:
    """Append, keeping the per-session list bounded (oldest dropped)."""
    events.append(event)
    if len(events) > MAX_EVENTS_PER_SESSION:
        del events[0 : len(events) - MAX_EVENTS_PER_SESSION]
