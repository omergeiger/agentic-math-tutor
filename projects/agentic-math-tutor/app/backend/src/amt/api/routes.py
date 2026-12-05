"""HTTP API for the chat shell: create session, stream a turn (SSE in a POST response), end session.

Session IDs travel in the URL path only for POSTs (never an EventSource URL, ADR-0001). Nothing is persisted and no
content reaches a log (access log is disabled at startup; handlers log only types and counts).
"""

from __future__ import annotations

import copy
import json
from collections.abc import AsyncIterator, Callable
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, model_validator

from amt.artifacts import function_grapher, number_line, quick_quiz
from amt.artifacts.registry import ArtifactError
from amt.curriculum.loader import Curriculum, CurriculumError
from amt.llm.base import LLMProvider
from amt.privacy.logging_filter import log_event
from amt.session.store import Session, SessionStore
from amt.teacher.view_model import ViewCatalog, ViewContext, build_teacher_view
from amt.tutor.agent import TutorAgent
from amt.tutor.events import make_event, record
from amt.tutor.state import WORKED_EXAMPLE

router = APIRouter(prefix="/api")

Lang = Literal["he", "en"]
Track = Literal["basic", "standard", "advanced"]


class CreateSession(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grade: Literal[7, 8, 9] | None = None  # defaults: 8, standard, he; a persona fixes all three
    track: Track | None = None
    lang: Lang | None = None
    persona_id: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_-]{1,16}$"
    )  # synthetic persona script id


class SessionOut(BaseModel):
    session_id: str
    grade: int
    track: str
    lang: str
    scripted: bool
    opening: str
    persona_id: str | None = None


class TurnIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(default="", max_length=2000)
    lang: Lang
    trigger: Literal["idle"] | None = None  # a client-side long-pause check-in carries no student text

    @model_validator(mode="after")
    def _text_unless_idle(self) -> TurnIn:
        if self.trigger is None and not self.text.strip():
            raise ValueError("text required")
        return self


def _store(request: Request) -> SessionStore:
    store: SessionStore = request.app.state.store
    return store


def _provider(request: Request) -> LLMProvider:
    provider: LLMProvider = request.app.state.provider
    return provider


def _agent(request: Request) -> TutorAgent:
    agent: TutorAgent = request.app.state.agent
    return agent


def _curriculum(request: Request) -> Curriculum:
    cur: Curriculum = request.app.state.curriculum
    return cur


def _sse(event: str, data: dict[str, Any]) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/personas")
def personas(request: Request) -> Response:
    """Synthetic demo personas that have a script (labels are invented first names, no real student), plus the
    free-try option lists from the curriculum and whether the provider is the scripted mock (AC-14.4)."""
    cur, agent = _curriculum(request), _agent(request)
    rows = [
        {"id": p.id, "label": p.label, "grade": p.grade, "track": p.track, "lang": p.language}
        for p in cur.personas.values()
        if agent.knows(p.id)
    ]
    options = {"grades": cur.grades, "tracks": cur.tracks, "languages": ["he", "en"]}
    body = {"personas": rows, "options": options, "scripted": _provider(request).is_scripted}
    return JSONResponse(body, headers={"Cache-Control": "no-store"})


@router.post("/sessions", response_model=SessionOut)
def create_session(body: CreateSession, request: Request, response: Response) -> SessionOut:
    response.headers["Cache-Control"] = (
        "no-store"  # the body holds the session id and the opening problem (D-S1-04)
    )
    provider = _provider(request)
    grade: int = body.grade or 8
    track: str = body.track or "standard"
    lang: str = body.lang or "he"
    pid = body.persona_id
    if pid is not None:
        agent = _agent(request)
        if not agent.knows(pid):
            raise HTTPException(status_code=422, detail="unknown_persona")
        p = _curriculum(request).personas[pid]
        grade, track, lang = p.grade, p.track, body.lang or p.language
    s = _store(request).create(grade, track, lang, pid)
    if pid is not None:
        opening = _agent(request).open(s.tutor, pid, s.grade, s.track, s.lang)
    else:
        s.tutor.grade, s.tutor.track = s.grade, s.track
        opening = provider.opening(s.lang)
    log_event("session_created", grade=s.grade, track=s.track, lang=s.lang, scripted_persona=pid is not None)
    return SessionOut(
        session_id=s.id,
        grade=s.grade,
        track=s.track,
        lang=s.lang,
        scripted=provider.is_scripted,
        opening=opening,
        persona_id=pid,
    )


@router.get("/sessions/{sid}/events")
def session_events(sid: str, request: Request, lang: Lang | None = None) -> Response:
    """Coded tutor events of this session (names and coded fields only, never message text) and the artifact rows of the
    teacher view: template display name plus one result label per row (ADR-0007 Amendments 3 and 4)."""
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    shown = lang or session.lang
    names = {t: n.get(shown) or n["en"] for t, n in request.app.state.teacher_names.items()}
    rows = quick_quiz.teacher_rows(session.tutor.events, names, _curriculum(request).artifact_label_map)
    return JSONResponse(
        {"events": session.tutor.events, "teacher_rows": rows}, headers={"Cache-Control": "no-store"}
    )


@router.get("/sessions/{sid}/teacher-view")
def teacher_view(sid: str, request: Request, lang: Lang | None = None) -> Response:
    """The teacher view model for a live session (ADR-0011): built per request from the coded event record and the curriculum,
    never stored or cached. HTTP 410 once the session has ended (AC-19.6); nothing about it is shown then."""
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    pid = session.persona_id
    completed = pid is not None and _agent(request).script_over(session.tutor, pid)
    ctx = ViewContext(pid, session.grade, session.track, session.lang, completed)
    view = build_teacher_view(
        session.tutor.events,
        ctx,
        ViewCatalog.from_curriculum(_curriculum(request), request.app.state.teacher_names),
        lang or session.lang,
    )
    return JSONResponse(view, headers={"Cache-Control": "no-store"})


Coord = Annotated[StrictInt | StrictFloat, Field(ge=-50, le=50, allow_inf_nan=False)]


class QuizAnswer(BaseModel):
    """One committed artifact answer. A quiz selection is an opaque option token issued for this artifact; free text is 200
    chars max. A number-line answer is `boundary`, `closed` and `direction`; a function-grapher answer is `handles` (0 to 2
    coordinate pairs) or `point`; `reset` and `interaction` (function grapher only) carry nothing."""

    model_config = ConfigDict(extra="forbid")
    kind: Literal["answer_submitted", "reset", "interaction"]
    option_id: str | None = Field(default=None, pattern=r"^o_[0-9a-f]{6}$")
    answer: str | None = Field(default=None, max_length=200)
    boundary: StrictInt | StrictFloat | None = Field(default=None, ge=-100, le=100, allow_inf_nan=False)
    closed: StrictBool | None = None
    direction: Literal["smaller", "larger"] | None = None
    handles: list[tuple[Coord, Coord]] | None = Field(default=None, max_length=2)
    point: tuple[Coord, Coord] | None = None


def _ends_pause(session: Session, agent: TutorAgent) -> None:
    """Any committed artifact event is student activity: the next long_pause can register again (ladder-config
    `signal_effects.resets_long_pause`). A scripted persona's signals live in its script."""
    if session.persona_id is None:
        agent.engine(session.tutor.track).end_pause(session.tutor)


@router.post("/sessions/{sid}/artifacts/{artifact_id}/answer")
def answer_artifact(sid: str, artifact_id: str, body: QuizAnswer, request: Request) -> Response:
    """Check one committed answer on the server (the key never reaches the client). Records the content-free artifact_event;
    the client gets only the verdict (quiz: `correct` or `incorrect`; number line also `partial`, and `reset` for a reset)."""
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    art = session.artifacts.get(artifact_id)
    if art is None:
        raise HTTPException(status_code=404, detail="artifact_gone")
    agent = _agent(request)
    allow = _curriculum(request).event_allow_list
    try:
        if isinstance(art, function_grapher.FunctionGrapherArtifact):
            if art.over_cap:  # event 61 onward: ignored, no error, no event
                return JSONResponse({"result": "none"}, headers={"Cache-Control": "no-store"})
            if body.kind in ("interaction", "reset"):
                record(
                    session.tutor.events,
                    art.interaction(allow) if body.kind == "interaction" else art.reset(allow),
                )
                _ends_pause(session, agent)
                shown_kind = "none" if body.kind == "interaction" else "reset"
                return JSONResponse({"result": shown_kind}, headers={"Cache-Control": "no-store"})
            if any(
                v is not None
                for v in (body.option_id, body.answer, body.boundary, body.closed, body.direction)
            ):
                raise ArtifactError("params_invalid")  # a grapher answer is `handles` or `point` only
            result, event = art.submit(allow, handles=body.handles, point=body.point)
        elif body.kind == "interaction":
            raise ArtifactError("params_invalid")
        elif isinstance(art, number_line.NumberLineArtifact):
            if body.kind == "reset":
                record(session.tutor.events, art.reset(allow))
                return JSONResponse({"result": "reset"}, headers={"Cache-Control": "no-store"})
            result, event = art.submit(
                allow, boundary=body.boundary, closed=body.closed, direction=body.direction
            )
        else:
            if body.kind != "answer_submitted":
                raise ArtifactError("params_invalid")
            result, event = art.submit(allow, option_id=body.option_id, answer=body.answer)
    except ArtifactError:
        raise HTTPException(status_code=422, detail="params_invalid") from None
    record(session.tutor.events, event)
    # A scripted persona's signal events live in its script (logging them twice is wrong). `partial` is a non-final answer
    # (ladder doc 6b/6c): it never feeds wrong_streak, but every submitted answer ends the pause (D-S12-01).
    if session.persona_id is None:
        if result in ("correct", "incorrect"):
            agent.engine(session.tutor.track).on_artifact_answer(session.tutor, result == "correct")
        else:
            _ends_pause(session, agent)
    log_event("artifact_answer", result=result)
    shown = (
        result
        if isinstance(art, number_line.NumberLineArtifact | function_grapher.FunctionGrapherArtifact)
        else ("correct" if result == "correct" else "incorrect")
    )
    return JSONResponse({"result": shown}, headers={"Cache-Control": "no-store"})


def _artifact_part(
    session: Session, cur: Curriculum, persona_id: str, lang: str, spec: dict[str, Any]
) -> bytes | None:
    """The SSE part for a scripted artifact message, or None for a template or mode not rendered yet. A refused build logs
    `artifact_failed` with its reason code and tells the client to fall back to text."""
    template = spec.get("template")
    if template == number_line.TEMPLATE_ID and spec.get("mode") not in number_line.SUPPORTED_MODES:
        return None
    if template == function_grapher.TEMPLATE_ID and spec.get("mode") not in (
        None,
        *function_grapher.SUPPORTED_MODES,
    ):
        return None
    if template not in (quick_quiz.TEMPLATE_ID, number_line.TEMPLATE_ID, function_grapher.TEMPLATE_ID):
        return None
    state = session.tutor
    in_worked_example = state.mode == WORKED_EXAMPLE  # server-side session state only, never a request field
    try:
        item = cur.item(str(spec.get("from_problem", "")), persona_id)
        builders: dict[str, Callable[..., Any]] = {
            number_line.TEMPLATE_ID: number_line.build,
            function_grapher.TEMPLATE_ID: function_grapher.build,
        }
        build: Callable[..., Any] = builders.get(str(template), quick_quiz.build)
        art = build(
            item,
            lang,
            state.rung,
            mode=spec.get("mode"),
            worked_example=in_worked_example,
        )
    except (ArtifactError, CurriculumError, KeyError) as exc:
        code = exc.reason_code if isinstance(exc, ArtifactError) else "params_invalid"
        record(
            state.events,
            make_event(
                cur.event_allow_list,
                "artifact_failed",
                {"template_id": str(template), "reason_code": code},
            ),
        )
        return _sse("artifact_failed", {"reason_code": code})
    session.add_artifact(art)
    return _sse("artifact", art.render())


@router.post("/sessions/{sid}/turns")
async def turn(sid: str, body: TurnIn, request: Request) -> StreamingResponse:
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    index = session.turns
    session.turns += 1
    provider = _provider(request)
    log_event("turn", n=session.turns, lang=body.lang)  # the student's text is never logged or stored
    agent = _agent(request)

    async def default_stream() -> AsyncIterator[bytes]:
        agent.observe(
            session.tutor, body.text, body.trigger == "idle"
        )  # coded signal events only; text discarded
        async for tok in provider.stream_reply(index, body.lang):
            yield _sse("token", {"t": tok})

    async def persona_stream(s: Session, persona_id: str) -> AsyncIterator[bytes]:
        before = copy.deepcopy(
            s.tutor
        )  # a failed turn must not advance the script, so a retry gets the same reply
        try:
            out = agent.respond(s.tutor, persona_id, body.lang, idle=body.trigger == "idle")
            if out is None:
                if body.trigger != "idle":
                    yield _sse("scripted_end", {})  # the persona's script is over; nothing is invented
                return
            for m in out:
                if m.divider_before:
                    yield _sse("divider", {"key": "checkDividerLabel"})
                yield _sse("message_start", {"kind": m.kind})
                async for tok in provider.stream_text(m.text):
                    yield _sse("token", {"t": tok})
                if m.artifact:
                    part = _artifact_part(s, _curriculum(request), persona_id, body.lang, m.artifact)
                    if part is not None:
                        yield part
        except Exception:
            s.tutor = before
            raise

    async def body_stream() -> AsyncIterator[bytes]:
        try:
            source = persona_stream(session, session.persona_id) if session.persona_id else default_stream()
            async for chunk in source:
                yield chunk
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
