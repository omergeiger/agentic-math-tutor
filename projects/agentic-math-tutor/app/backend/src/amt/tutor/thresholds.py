"""Ladder thresholds read from ladder-config: defaults per track, stated-preference targets and allowed ranges (D-G44-07).

Pure functions over the loaded ladder document, no state and no student content.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def default_threshold(ladder: Mapping[str, Any], track: str, parameter: str) -> int:
    """Track value if set, else the `default` block, else the worked-example block (`worked_example_return_fails`)."""
    override = (ladder.get("tracks", {}).get(track) or {}).get(parameter)
    if override:
        return int(override)
    if parameter in ladder["default"]:
        return int(ladder["default"][parameter])
    return int(ladder["worked_example_mode"][parameter])


def preferred_threshold(ladder: Mapping[str, Any], preference: str | None, parameter: str) -> int | None:
    """Target of a stated preference for a parameter: `p`, `p_max` or `p_min` in `stated_preferences[preference]`."""
    spec = ladder.get("stated_preferences", {}).get(preference or "")
    if not isinstance(spec, Mapping):
        return None
    for key in (parameter, f"{parameter}_max", f"{parameter}_min"):
        if isinstance(spec.get(key), int):
            return int(spec[key])
    return None


def clamp_threshold(ladder: Mapping[str, Any], parameter: str, value: int) -> int:
    """Keep an adjustment inside ladder-config `ranges`."""
    rng = ladder.get("ranges", {}).get(parameter)
    if not rng:
        return value
    return max(int(rng[0]), min(int(rng[1]), value))
