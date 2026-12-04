"""Provider abstraction (ADR-0002). The tutor calls this interface; only the scripted mock exists in this slice."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol


class LLMProvider(Protocol):
    is_scripted: bool

    def opening(self, lang: str) -> str: ...

    def stream_reply(self, turn_index: int, lang: str) -> AsyncIterator[str]: ...

    def stream_text(self, text: str) -> AsyncIterator[str]:
        """Stream already-composed text with the provider's pacing (the tutor agent composes, the provider only paces)."""
        ...
