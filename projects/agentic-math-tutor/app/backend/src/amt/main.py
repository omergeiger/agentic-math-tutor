"""App factory. One process serves the API and the built SPA from the same origin (ADR-0001)."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import yaml
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from amt.api.loopback import LoopbackOnly
from amt.api.routes import router
from amt.config import Config, load_config
from amt.curriculum.loader import Curriculum
from amt.llm.mock import MockProvider
from amt.session.store import SessionStore
from amt.tutor.agent import TutorAgent


def create_app(config: Config | None = None, clock: Callable[[], float] = time.monotonic) -> FastAPI:
    cfg = config or load_config()
    # URLs carry session ids (minors-privacy rule 6): the access log stays off even when started by bare uvicorn (D-S2-10).
    logging.getLogger("uvicorn.access").disabled = True
    # Built-in FastAPI telemetry is off: no spans, metrics or logs about requests (AMT_OTEL_EXPORTER=none, ADR-0009).
    app = FastAPI(
        title="Agentic Math Tutor",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
        telemetry={"tracing": False, "metrics": False, "logs": False},
    )
    curriculum = Curriculum(cfg.curriculum_dir, cfg.curriculum_version)
    app.state.config = cfg
    app.state.store = SessionStore(cfg.session_ttl_s, clock)
    provider = MockProvider(curriculum, cfg.data_dir / "mock_replies.yaml", cfg.mock_delay_ms)
    app.state.curriculum = curriculum
    strings = yaml.safe_load((cfg.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))
    app.state.teacher_names = {t: dict(names) for t, names in strings["templates"].items()}
    app.state.provider = provider
    app.state.agent = TutorAgent(provider.scenarios, curriculum)
    app.add_middleware(LoopbackOnly)
    app.include_router(router)
    if cfg.frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=cfg.frontend_dist, html=True), name="spa")
    return app


def __getattr__(name: str) -> FastAPI:
    """`amt.main:app` is built on first access, never at import, so the launcher can refuse an unsafe config cleanly (D-S2-07)."""
    if name == "app":
        return create_app()
    raise AttributeError(name)
