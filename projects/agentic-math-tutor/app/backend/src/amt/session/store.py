"""In-memory session store (ADR-0003). Random 128-bit IDs, idle TTL, nothing written to disk.

A session holds only coarse attributes and a turn counter: no message text, no transcript.
"""

from __future__ import annotations

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from amt.freetry.planner import FreeTryState
from amt.tutor.state import TutorState

if TYPE_CHECKING:
    from amt.artifacts.equation_balancer import EquationBalancerArtifact
    from amt.artifacts.function_grapher import FunctionGrapherArtifact
    from amt.artifacts.geometry_construction import GeometryConstructionArtifact
    from amt.artifacts.number_line import NumberLineArtifact
    from amt.artifacts.quick_quiz import QuizArtifact

MAX_ARTIFACTS_PER_SESSION = 32
LANGS = {"he", "en"}
TRACKS = {"basic", "standard", "advanced"}


@dataclass
class Session:
    id: str
    grade: int
    track: str
    lang: str
    last_seen: float
    turns: int = 0
    ended: bool = field(default=False)
    persona_id: str | None = None  # synthetic demo persona (a script id such as P05), never a real student
    tutor: TutorState = field(default_factory=TutorState)  # ladder position and coded events, no text
    free: FreeTryState = field(
        default_factory=FreeTryState
    )  # free-try problem refs and counters, never typed text
    artifacts: dict[
        str,
        QuizArtifact
        | NumberLineArtifact
        | FunctionGrapherArtifact
        | EquationBalancerArtifact
        | GeometryConstructionArtifact,
    ] = field(
        default_factory=dict
    )  # shown artifacts by id: server-side answer key, in memory, gone with the session
    render_failed: set[str] = field(
        default_factory=set
    )  # artifact ids whose client render failure is logged (once each)

    def add_artifact(
        self,
        art: QuizArtifact
        | NumberLineArtifact
        | FunctionGrapherArtifact
        | EquationBalancerArtifact
        | GeometryConstructionArtifact,
    ) -> None:
        self.artifacts[art.artifact_id] = art
        while len(self.artifacts) > MAX_ARTIFACTS_PER_SESSION:
            del self.artifacts[next(iter(self.artifacts))]


class SessionStore:
    def __init__(self, ttl_s: int, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl_s
        self._clock = clock
        self._sessions: dict[str, Session] = {}

    def create(self, grade: int, track: str, lang: str, persona_id: str | None = None) -> Session:
        self._sweep()
        sid = secrets.token_hex(16)
        s = Session(
            id=sid, grade=grade, track=track, lang=lang, last_seen=self._clock(), persona_id=persona_id
        )
        self._sessions[sid] = s
        return s

    def get(self, sid: str) -> Session | None:
        self._sweep()
        s = self._sessions.get(sid)
        if s is not None:
            s.last_seen = self._clock()
        return s

    def end(self, sid: str) -> bool:
        return self._sessions.pop(sid, None) is not None

    def __len__(self) -> int:
        return len(self._sessions)

    def _sweep(self) -> None:
        now = self._clock()
        for sid in [k for k, v in self._sessions.items() if now - v.last_seen > self._ttl]:
            del self._sessions[sid]
