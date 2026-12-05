"""Runtime configuration (deploy/config/.env.example). Privacy-safe defaults; demo-build locks (ADR-0003, ADR-0008, ADR-0010)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
OTEL_EXPORTERS = {"none", "console", "file"}
PINNED_CURRICULUM_VERSION = "0.9"  # D-S1-07: the served curriculum is pinned, never "highest directory"
PROJECT_ROOT = Path(__file__).resolve().parents[4]  # projects/agentic-math-tutor
REPO_ROOT = PROJECT_ROOT.parents[1]
PROVIDERS = {"mock", "live"}
DAY_CAP_CEILING_USD = (
    5.0  # live-mode hard ceilings (of the 30 USD total); env can lower them, never raise them
)
CUMULATIVE_CAP_CEILING_USD = 22.0
DEFAULT_SPEND_TALLY = Path.home() / ".amt" / "spend_tally.json"  # numbers only, outside the repo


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
    live_model: str = "claude-sonnet-5-5"  # AMT_LIVE_MODEL; only used when provider == "live"
    live_timeout_s: float = 20.0
    live_day_cap_usd: float = DAY_CAP_CEILING_USD
    live_cumulative_cap_usd: float = CUMULATIVE_CAP_CEILING_USD
    live_session_cap_usd: float = 1.0
    live_price_in_per_mtok: float = 2.0  # claude-sonnet-5-5 list price; change with the model
    live_price_out_per_mtok: float = 10.0
    spend_tally_path: Path = DEFAULT_SPEND_TALLY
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


def _number(e: dict[str, str], name: str, default: float) -> float:
    raw = (e.get(name) or "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a number") from None
    if not value > 0:
        raise ConfigError(f"{name} must be positive")
    return value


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
        live_model=(e.get("AMT_LIVE_MODEL") or "claude-sonnet-5-5").strip(),
        live_timeout_s=_number(e, "AMT_LIVE_TIMEOUT_S", 20.0),
        live_day_cap_usd=_number(e, "AMT_LIVE_DAY_CAP_USD", DAY_CAP_CEILING_USD),
        live_cumulative_cap_usd=_number(e, "AMT_LIVE_CUMULATIVE_CAP_USD", CUMULATIVE_CAP_CEILING_USD),
        live_session_cap_usd=_number(e, "AMT_LIVE_SESSION_CAP_USD", 1.0),
        live_price_in_per_mtok=_number(e, "AMT_LIVE_PRICE_IN_PER_MTOK", 2.0),
        live_price_out_per_mtok=_number(e, "AMT_LIVE_PRICE_OUT_PER_MTOK", 10.0),
        spend_tally_path=Path(e["AMT_SPEND_TALLY_PATH"]).expanduser()
        if e.get("AMT_SPEND_TALLY_PATH")
        else DEFAULT_SPEND_TALLY,
    )
    check_locks(cfg)
    return cfg


def check_locks(cfg: Config) -> None:
    """Demo-build locks: loopback only, mock provider only, no content logging, no persistence."""
    if cfg.host not in LOOPBACK_HOSTS:
        raise ConfigError("AMT_HOST must be a loopback address in the demo build")
    if cfg.workers != 1:
        raise ConfigError("the demo build runs a single worker (in-memory sessions, ADR-0003)")
    if cfg.provider not in PROVIDERS:
        raise ConfigError(
            "AMT_PROVIDER must be mock (default) or live; live needs the ADR-0010 gate (Q-TERMS), see deploy/RUNBOOK.md"
        )
    if cfg.provider == "live":
        check_live(cfg)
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


def check_live(cfg: Config) -> None:
    """Live-mode locks: caps never above the ceilings, and the spend tally never inside the repo (it would be committable)."""
    if cfg.live_day_cap_usd > DAY_CAP_CEILING_USD or cfg.live_cumulative_cap_usd > CUMULATIVE_CAP_CEILING_USD:
        raise ConfigError("live spend caps cannot exceed 5 USD per day and 22 USD cumulative")
    if cfg.live_session_cap_usd > cfg.live_day_cap_usd:
        raise ConfigError("the per-session cap cannot exceed the per-day cap")
    tally = cfg.spend_tally_path.expanduser().resolve()
    if tally == REPO_ROOT or REPO_ROOT in tally.parents:
        raise ConfigError("AMT_SPEND_TALLY_PATH must be outside the repository")
