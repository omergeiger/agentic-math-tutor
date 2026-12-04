"""Scripted mock provider (ADR-0002): deterministic, no network, no model, no paid call.

Scripts come from data/mock_replies.yaml; glossary terms and the problem statement are injected from the curriculum.
The provider never receives or stores the student's text, so there is nothing content-bearing to log or persist.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import yaml

from amt.curriculum.loader import Curriculum
from amt.tutor.script import ScenarioBook

_TERM = re.compile(r"\{term:([a-z0-9-]+)\}")


def tokenize(text: str) -> list[str]:
    """Split into word-sized chunks (keeping trailing spaces) so math spans can be open while streaming."""
    return re.findall(r"\S+\s*|\s+", text)


class MockProvider:
    is_scripted = True

    def __init__(self, curriculum: Curriculum, script_path: Path, delay_ms: int = 0) -> None:
        self._cur = curriculum
        self._delay = delay_ms / 1000
        doc: dict[str, Any] = yaml.safe_load(script_path.read_text(encoding="utf-8"))
        self._doc = doc
        self.scenarios = ScenarioBook(doc, curriculum)  # persona scripts, validated at startup

    def _fill(self, template: str, lang: str) -> str:
        return _TERM.sub(lambda m: self._cur.term(m.group(1), lang), template)

    def opening(self, lang: str) -> str:
        problem = self._cur.problem_statement(self._doc["skill_id"], self._doc["problem_id"], lang)
        return self._fill(self._doc["opening"][lang], lang).replace("{problem}", problem)

    def reply(self, turn_index: int, lang: str) -> str:
        replies: list[str] = self._doc["replies"][lang]
        return self._fill(replies[turn_index % len(replies)], lang)

    async def stream_text(self, text: str) -> AsyncIterator[str]:
        for tok in tokenize(text):
            if self._delay:
                await asyncio.sleep(self._delay)
            yield tok

    def stream_reply(self, turn_index: int, lang: str) -> AsyncIterator[str]:
        return self.stream_text(self.reply(turn_index, lang))
