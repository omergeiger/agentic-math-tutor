"""Spend guard for the live provider: per-session and per-day accounting, a cumulative cap, and a latch that stops all calls.

Counters hold numbers only (tokens, dollars, a date string): no text, no session content (minors-privacy, D2). The per-day and
cumulative tally may be persisted to a local numbers-only JSON file OUTSIDE the repo (default ~/.amt/spend_tally.json; a path
inside the repo is refused by config). A corrupt tally fails closed (treated as capped).

A call must `reserve` a worst-case cost first; it is settled to the real usage afterwards. Nothing is sent when a cap would be
exceeded, so once a cap is reached no further call is made.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

OK = "ok"
SESSION_CAP = "session_cap"
GLOBAL_CAP = "global_cap"
KEEP_DAYS = 7
MAX_SESSIONS_TRACKED = 1000


@dataclass(frozen=True)
class SpendLimits:
    day_usd: float = 5.0
    cumulative_usd: float = 22.0  # of the 30 USD hard cap: the rest is headroom
    session_usd: float = 1.0
    price_in_per_mtok: float = 2.0  # claude-sonnet-5-5 list price, configurable (AMT_LIVE_PRICE_IN_PER_MTOK / AMT_LIVE_PRICE_OUT_PER_MTOK)
    price_out_per_mtok: float = 10.0

    def cost(self, tokens_in: int, tokens_out: int) -> float:
        return (tokens_in * self.price_in_per_mtok + tokens_out * self.price_out_per_mtok) / 1_000_000


@dataclass
class Reservation:
    session_key: str
    usd: float
    settled: bool = False


class SpendGuard:
    def __init__(
        self,
        limits: SpendLimits | None = None,
        tally_path: Path | None = None,
        today: Callable[[], str] = lambda: date.today().isoformat(),
    ) -> None:
        self.limits = limits or SpendLimits()
        self._path = tally_path
        self._today = today
        self._sessions: dict[str, float] = {}
        self._days: dict[str, dict[str, float]] = {}
        self._cumulative = 0.0
        self._tokens_total = 0
        self._corrupt = False
        self._load()

    # ---- persistence (numbers only) ---------------------------------------------------------------------------------
    def _load(self) -> None:
        if self._path is None or not self._path.exists():
            return
        try:
            doc = json.loads(self._path.read_text(encoding="utf-8"))
            self._cumulative = float(doc["cumulative_usd"])
            self._tokens_total = int(doc.get("cumulative_tokens", 0))
            self._days = {
                str(d): {"usd": float(v["usd"]), "tokens": float(v.get("tokens", 0))}
                for d, v in doc["days"].items()
            }
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self._corrupt = True  # fail closed: an unreadable tally never means "nothing spent"

    def _save(self) -> None:
        if self._path is None:
            return
        keep = dict(sorted(self._days.items())[-KEEP_DAYS:])
        doc = {
            "version": 1,
            "cumulative_usd": round(self._cumulative, 6),
            "cumulative_tokens": self._tokens_total,
            "days": keep,
        }
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self._path.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            os.replace(tmp, self._path)
        except OSError:
            pass  # in-memory counters still enforce the caps for this process

    # ---- accounting -------------------------------------------------------------------------------------------------
    def day_usd(self) -> float:
        return self._days.get(self._today(), {}).get("usd", 0.0)

    def cumulative_usd(self) -> float:
        return self._cumulative

    def session_usd(self, session_key: str) -> float:
        return self._sessions.get(session_key, 0.0)

    def reserve(
        self, session_key: str, est_tokens_in: int, max_tokens_out: int
    ) -> tuple[str, Reservation | None]:
        """Worst-case reservation. Returns (status, reservation); a reservation only when status is `ok`."""
        usd = self.limits.cost(est_tokens_in, max_tokens_out)
        lim = self.limits
        if self._corrupt or self.day_usd() + usd > lim.day_usd or self._cumulative + usd > lim.cumulative_usd:
            return GLOBAL_CAP, None
        if self.session_usd(session_key) + usd > lim.session_usd:
            return SESSION_CAP, None
        res = Reservation(session_key, usd)
        self._add(session_key, usd, 0)  # held until settled
        return OK, res

    def settle(self, res: Reservation, tokens_in: int, tokens_out: int) -> None:
        """Replace the reservation with the real cost (never below what was actually used)."""
        if res.settled:
            return
        res.settled = True
        self._add(res.session_key, self.limits.cost(tokens_in, tokens_out) - res.usd, tokens_in + tokens_out)

    def release(self, res: Reservation, charge: bool) -> None:
        """A call that returned no usage. `charge` keeps the reservation (a transport failure may still have been billed)."""
        if res.settled:
            return
        res.settled = True
        if not charge:
            self._add(res.session_key, -res.usd, 0)

    def _add(self, session_key: str, usd: float, tokens: int) -> None:
        day = self._days.setdefault(self._today(), {"usd": 0.0, "tokens": 0.0})
        day["usd"] = max(0.0, day["usd"] + usd)
        day["tokens"] += tokens
        self._cumulative = max(0.0, self._cumulative + usd)
        self._tokens_total += tokens
        self._sessions[session_key] = max(0.0, self._sessions.get(session_key, 0.0) + usd)
        while len(self._sessions) > MAX_SESSIONS_TRACKED:
            del self._sessions[next(iter(self._sessions))]
        self._save()

    def forget_session(self, session_key: str) -> None:
        self._sessions.pop(session_key, None)

    def snapshot(self) -> dict[str, float]:
        """Numbers only, for the eval script and the runbook check."""
        return {
            "day_usd": round(self.day_usd(), 6),
            "cumulative_usd": round(self._cumulative, 6),
            "day_cap_usd": self.limits.day_usd,
            "cumulative_cap_usd": self.limits.cumulative_usd,
        }
