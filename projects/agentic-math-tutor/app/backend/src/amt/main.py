"""App factory. One process serves the API and the built SPA from the same origin (ADR-0001)."""

from __future__ import annotations

import time
from collections.abc import Callable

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
    app.state.provider = provider
    app.state.agent = TutorAgent(provider.scenarios, curriculum)
    app.add_middleware(LoopbackOnly)
    app.include_router(router)
    if cfg.frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=cfg.frontend_dist, html=True), name="spa")
    return app


def _default_app() -> FastAPI:
    return create_app()


app = _default_app()
