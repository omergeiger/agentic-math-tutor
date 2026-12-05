"""Runtime configuration (deploy/config/.env.example). Privacy-safe defaults; demo-build locks (ADR-0003, ADR-0008, ADR-0010)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
OTEL_EXPORTERS = {"none", "console", "file"}
PINNED_CURRICULUM_VERSION = "0.9"  # D-S1-07: the served curriculum is pinned, never "highest directory"
PROJECT_ROOT = Path(__file__).resolve().parents[4]  # projects/agentic-math-tutor


class ConfigError(RuntimeError):
    """Startup refused: a locked setting was changed. Messages never include content."""


@dataclass(frozen=True)
class Config:
    host: str = "127.0.0.1"
    port: int = 8000
    provider: str = "mock"
    log_content: bool = False
    persistence: str = "off"
    curriculum_dir: Path = PROJECT_ROOT / "curriculum"
    curriculum_version: str = PINNED_CURRICULUM_VERSION
    workers: int = 1  # ADR-0003: sessions live in one process, so more than one worker is refused
    data_dir: Path = Path(__file__).resolve().parents[2] / "data"
    frontend_dist: Path = PROJECT_ROOT / "app" / "frontend" / "dist"
    mock_delay_ms: int = 20
    session_ttl_s: int = 30 * 60
    cohort_learning: bool = False  # privacy.cohort_learning (AC-15.2); locked off in the demo build
    aggregate_min_group_size: int = 10  # privacy.aggregate_min_group_size (AC-15.3, ADR-0003)
    otel_exporter: str = "none"  # none (default), console or file; local only (ADR-0009 item 6, Q-OTEL a)
    demo_autofill: bool = (
        True  # O13: scripted persona sessions pre-fill and lock the student's next reply (mock provider only)
    )
    otel_dir: Path = (
        Path(__file__).resolve().parents[2] / ".otel"
    )  # gitignored; the only place telemetry files go


def _min_group_size(value: str | None) -> int:
    """Parse AMT_AGGREGATE_MIN_GROUP_SIZE. Fail closed: a non-integer value is a ConfigError, never a silent default
    or a lower threshold (D-G44-03-A, AC-15.3). Unset means the default of 10."""
    if value is None or value.strip() == "":
        return 10
    try:
        return int(value.strip())
    except ValueError:
        raise ConfigError(
            "AMT_AGGREGATE_MIN_GROUP_SIZE must be a whole number of at least 10 (privacy.aggregate_min_group_size)"
        ) from None


def _flag(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def _workers(raw: str | None) -> int:
    if not raw or not raw.strip():
        return 1
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError("WEB_CONCURRENCY must be an integer") from exc


def load_config(env: dict[str, str] | None = None) -> Config:
    e = dict(os.environ if env is None else env)
    cfg = Config(
        host=e.get("AMT_HOST", "127.0.0.1"),
        port=int(e.get("AMT_PORT", "8000")),
        provider=e.get("AMT_PROVIDER", "mock"),
        log_content=_flag(e.get("AMT_LOG_CONTENT")),
        persistence=e.get("AMT_PERSISTENCE", "off") or "off",
        curriculum_dir=Path(e["AMT_CURRICULUM_DIR"])
        if e.get("AMT_CURRICULUM_DIR")
        else Config.curriculum_dir,
        curriculum_version=e.get("AMT_CURRICULUM_VERSION") or PINNED_CURRICULUM_VERSION,
        workers=_workers(e.get("WEB_CONCURRENCY")),
        mock_delay_ms=int(e.get("AMT_MOCK_DELAY_MS", "20")),
        cohort_learning=_flag(e.get("AMT_COHORT_LEARNING")),
        aggregate_min_group_size=_min_group_size(e.get("AMT_AGGREGATE_MIN_GROUP_SIZE")),
        otel_exporter=(e.get("AMT_OTEL_EXPORTER") or "none").strip().lower(),
        demo_autofill=e.get("AMT_DEMO_AUTOFILL", "1").strip().lower() not in {"0", "false", "no", "off"},
    )
    check_locks(cfg)
    return cfg


def check_locks(cfg: Config) -> None:
    """Demo-build locks: loopback only, mock provider only, no content logging, no persistence."""
    if cfg.host not in LOOPBACK_HOSTS:
        raise ConfigError("AMT_HOST must be a loopback address in the demo build")
    if cfg.workers != 1:
        raise ConfigError("the demo build runs a single worker (in-memory sessions, ADR-0003)")
    if cfg.provider != "mock":
        raise ConfigError(
            "only AMT_PROVIDER=mock is implemented; a live provider needs the ADR-0010 gate (Q-TERMS)"
        )
    if cfg.log_content:
        raise ConfigError("AMT_LOG_CONTENT cannot be enabled in the demo build")
    if cfg.persistence != "off":
        raise ConfigError("AMT_PERSISTENCE must be off in the demo build")
    if cfg.cohort_learning:
        raise ConfigError("privacy.cohort_learning (AMT_COHORT_LEARNING) cannot be enabled in the demo build")
    if cfg.aggregate_min_group_size < 10:
        raise ConfigError("privacy.aggregate_min_group_size must be at least 10 (ADR-0003, AC-15.3)")
    if cfg.otel_exporter not in OTEL_EXPORTERS:
        raise ConfigError(
            "AMT_OTEL_EXPORTER must be none, console or file (no network exporter in the demo build)"
        )
