"""HTTP API for the chat shell: create session, stream a turn (SSE in a POST response), end session.

Session IDs travel in the URL path only for POSTs (never an EventSource URL, ADR-0001). Nothing is persisted and no
content reaches a log (access log is disabled at startup; handlers log only types and counts).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from amt.llm.base import LLMProvider
from amt.privacy.logging_filter import log_event
from amt.session.store import SessionStore

router = APIRouter(prefix="/api")

Lang = Literal["he", "en"]
Track = Literal["basic", "standard", "advanced"]


class CreateSession(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grade: Literal[7, 8, 9] = 8
    track: Track = "standard"
    lang: Lang = "he"


class SessionOut(BaseModel):
    session_id: str
    grade: int
    track: str
    lang: str
    scripted: bool
    opening: str


class TurnIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=2000)
    lang: Lang


def _store(request: Request) -> SessionStore:
    store: SessionStore = request.app.state.store
    return store


def _provider(request: Request) -> LLMProvider:
    provider: LLMProvider = request.app.state.provider
    return provider


def _sse(event: str, data: dict[str, str]) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/sessions", response_model=SessionOut)
def create_session(body: CreateSession, request: Request) -> SessionOut:
    s = _store(request).create(body.grade, body.track, body.lang)
    provider = _provider(request)
    log_event("session_created", grade=s.grade, track=s.track, lang=s.lang)
    return SessionOut(
        session_id=s.id,
        grade=s.grade,
        track=s.track,
        lang=s.lang,
        scripted=provider.is_scripted,
        opening=provider.opening(s.lang),
    )


@router.post("/sessions/{sid}/turns")
async def turn(sid: str, body: TurnIn, request: Request) -> StreamingResponse:
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    index = session.turns
    session.turns += 1
    provider = _provider(request)
    log_event("turn", n=session.turns, lang=body.lang)  # the student's text is never logged or stored

    async def body_stream() -> AsyncIterator[bytes]:
        try:
            async for tok in provider.stream_reply(index, body.lang):
                yield _sse("token", {"t": tok})
            yield _sse("done", {})
        except Exception:  # noqa: BLE001 - surface a content-free error event, never exception text
            log_event("provider_error")
            yield _sse("error", {"key": "provider_error"})

    return StreamingResponse(
        body_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )


@router.post("/sessions/{sid}/end", status_code=204)
def end_session(sid: str, request: Request) -> Response:
    _store(request).end(sid)
    log_event("session_ended")
    return Response(status_code=204)
