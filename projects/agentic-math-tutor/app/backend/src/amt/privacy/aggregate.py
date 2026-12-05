"""Cross-session anonymized aggregates (AC-15.2, AC-15.3, ADR-0011 decision 6, ADR-0003).

Designed in, switched off: `Config.cohort_learning` is False and the demo build refuses True (config.check_locks). No sink
exists in the MVP; `flush` takes a caller-supplied one for tests. A cell is a coarse key (skill, grade, track, language)
with session counts per outcome label. Nothing else is accepted: no session id, no timestamp, no persona or free-try
label, no free text. A cell with fewer than `min_group_size` sessions is neither written nor exposed (checked at write
time in `flush` and again at read time in `cells`). No totals are exposed, so a small cell cannot be derived by
subtraction (complementary suppression by omission).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

DEFAULT_MIN_GROUP_SIZE = 10
_CODE = re.compile(r"^[a-z0-9_-]{1,40}$")  # identifier-shaped codes only; free text cannot pass
CellKey = tuple[str, str, str, str]  # skill_id, grade, track, lang


@dataclass
class AggregateAccumulator:
    enabled: bool = False
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE
    _cells: dict[CellKey, dict[str, int]] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if self.min_group_size < 2:
            raise ValueError("min_group_size must be at least 2")

    def add_session(self, skill_id: str, grade: str, track: str, lang: str, outcome: str) -> bool:
        """Count one ended session in one cell. Returns False (and stores nothing) when switched off."""
        if not self.enabled:
            return False
        key = (skill_id, grade, track, lang)
        for code in (*key, outcome):
            if not isinstance(code, str) or not _CODE.match(code):
                raise ValueError("aggregate inputs must be short identifier codes")
        cell = self._cells.setdefault(key, {})
        cell[outcome] = cell.get(outcome, 0) + 1
        return True

    def cells(self) -> list[dict[str, object]]:
        """Read view: only cells at or above the minimum group size, with counts only."""
        if not self.enabled:
            return []
        out: list[dict[str, object]] = []
        for (skill, grade, track, lang), outcomes in sorted(self._cells.items()):
            sessions = sum(outcomes.values())
            if sessions < self.min_group_size:
                continue
            out.append(
                {
                    "skill_id": skill,
                    "grade": grade,
                    "track": track,
                    "lang": lang,
                    "sessions": sessions,
                    "outcomes": dict(sorted(outcomes.items())),
                }
            )
        return out

    def flush(self, sink: Callable[[dict[str, object]], None]) -> int:
        """Write the publishable cells to `sink`; returns how many were written."""
        rows = self.cells()
        for row in rows:
            sink(row)
        return len(rows)
