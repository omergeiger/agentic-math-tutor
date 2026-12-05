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
from amt.config import Config, ConfigError, load_config
from amt.curriculum.loader import Curriculum
from amt.freetry.data import FreeTryData
from amt.freetry.planner import FreeTry
from amt.llm.anthropic_provider import AnthropicProvider
from amt.llm.http import HttpClient, UrllibClient
from amt.llm.keys import ApiKeyError, resolve_api_key
from amt.llm.mock import MockProvider
from amt.llm.spend import SpendGuard, SpendLimits
from amt.session.store import SessionStore
from amt.telemetry import Telemetry, configure
from amt.tutor.agent import TutorAgent
from amt.tutor.live import LiveTutor


async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    """422 body with the field location and the error type only. FastAPI's default also echoes `input` (and `msg`/`ctx` can
    quote it), which would send a student's text back in a response (D-S10-10, minors-privacy)."""
    detail = [
        {"loc": [str(x) for x in e.get("loc", ())], "type": str(e.get("type", "invalid"))}
        for e in exc.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=422, headers={"Cache-Control": "no-store"})


def create_app(
    config: Config | None = None,
    clock: Callable[[], float] = time.monotonic,
    http: HttpClient | None = None,
    api_key: str | None = None,
) -> FastAPI:
    """`http` and `api_key` are test seams for AMT_PROVIDER=live: tests inject a fake HTTP client and a fake key, so no test
    reads the real key file or reaches the network."""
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
    mock = MockProvider(curriculum, cfg.data_dir / "mock_replies.yaml", cfg.mock_delay_ms)
    provider: MockProvider | AnthropicProvider = (
        mock  # personas stay scripted in every mode (their scenario book is the mock's)
    )
    live_provider: AnthropicProvider | None = None
    if cfg.provider == "live":
        limits = SpendLimits(
            cfg.live_day_cap_usd,
            cfg.live_cumulative_cap_usd,
            cfg.live_session_cap_usd,
            cfg.live_price_in_per_mtok,
            cfg.live_price_out_per_mtok,
        )
        guard = SpendGuard(limits, cfg.spend_tally_path)
        try:
            key = api_key if api_key is not None else resolve_api_key()
        except (
            ApiKeyError
        ) as exc:  # startup refuses with a clear message; it never names the key or the file contents
            raise ConfigError(str(exc)) from None
        live_provider = AnthropicProvider(
            key, http or UrllibClient(), guard, cfg.live_model, cfg.live_timeout_s
        )
        provider = live_provider
    app.state.curriculum = curriculum
    strings = yaml.safe_load((cfg.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))
    app.state.teacher_names = {t: dict(names) for t, names in strings["templates"].items()}
    app.state.provider = provider
    app.state.agent = TutorAgent(mock.scenarios, curriculum)
    # the free-try matcher data is validated here: an invalid cues file stops startup, it never degrades to "no match"
    ft_data = FreeTryData.load(curriculum)
    app.state.freetry = FreeTry(curriculum, ft_data, app.state.agent)
    app.state.live = (
        LiveTutor(live_provider, curriculum, ft_data, cfg.data_dir / "live_strings.yaml")
        if live_provider is not None
        else None
    )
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
