"""Allow-list log formatting (minors-privacy rule 6): only event types and IDs, never content.

Application code logs through `log_event`; there is no path that accepts free text from a student or a tutor reply.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger("amt")
_SAFE = re.compile(r"^[a-z0-9_.:-]{1,64}$")


def log_event(event: str, **fields: int | str | bool) -> None:
    """`event` and keys must be short identifiers; values may only be ints, bools or short identifiers."""
    if not _SAFE.match(event):
        raise ValueError("event name must be a short identifier")
    parts = []
    for k, v in sorted(fields.items()):
        if not _SAFE.match(k):
            raise ValueError("field name must be a short identifier")
        if isinstance(v, str) and not _SAFE.match(v):
            raise ValueError("string field values must be short identifiers (no content)")
        parts.append(f"{k}={v}")
    logger.info("%s %s", event, " ".join(parts))
