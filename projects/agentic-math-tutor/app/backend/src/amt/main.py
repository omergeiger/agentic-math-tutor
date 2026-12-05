"""App factory. One process serves the API and the built SPA from the same origin (ADR-0001)."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import yaml
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from amt.api.loopback import LoopbackOnly
from amt.api.routes import router
from amt.config import Config, load_config
from amt.curriculum.loader import Curriculum
from amt.freetry.data import FreeTryData
from amt.freetry.planner import FreeTry
from amt.llm.mock import MockProvider
from amt.session.store import SessionStore
from amt.telemetry import Telemetry, configure
from amt.tutor.agent import TutorAgent


async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    """422 body with the field location and the error type only. FastAPI's default also echoes `input` (and `msg`/`ctx` can
    quote it), which would send a student's text back in a response (D-S10-10, minors-privacy)."""
    detail = [
        {"loc": [str(x) for x in e.get("loc", ())], "type": str(e.get("type", "invalid"))}
        for e in exc.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=422, headers={"Cache-Control": "no-store"})


def create_app(config: Config | None = None, clock: Callable[[], float] = time.monotonic) -> FastAPI:
    cfg = config or load_config()
    # URLs carry session ids (minors-privacy rule 6): the access log stays off even when started by bare uvicorn (D-S2-10).
    logging.getLogger("uvicorn.access").disabled = True
    # Built-in FastAPI telemetry stays off (it records request routes, which carry session ids). Our own allow-listed,
    # local-only telemetry is installed here instead (ADR-0009 item 6); default exporter none emits nothing.
    configure(Telemetry(cfg.otel_exporter, cfg.otel_dir))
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
    # the free-try matcher data is validated here: an invalid cues file stops startup, it never degrades to "no match"
    app.state.freetry = FreeTry(curriculum, FreeTryData.load(curriculum), app.state.agent)
    app.add_exception_handler(RequestValidationError, _validation_error)  # type: ignore[arg-type]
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
