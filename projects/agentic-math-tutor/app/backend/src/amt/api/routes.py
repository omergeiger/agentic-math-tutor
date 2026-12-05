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

from amt.artifacts import equation_balancer, function_grapher, geometry_construction, number_line, quick_quiz
from amt.artifacts.registry import ArtifactError
from amt.curriculum.loader import Curriculum, CurriculumError
from amt.freetry.planner import FreeTry
from amt.llm.base import LLMProvider
from amt.privacy.logging_filter import log_event
from amt.session.store import Session, SessionStore
from amt.teacher.view_model import ViewCatalog, ViewContext, build_teacher_view
from amt.telemetry import get_telemetry
from amt.tutor.agent import TutorAgent
from amt.tutor.events import make_event, record
from amt.tutor.live import NUDGE_KEYS, LiveResult, LiveTutor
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
    opening: str  # a persona's first problem; empty for free try, which starts in the lobby (see free_try)
    persona_id: str | None = None
    autofill: bool = (
        False  # O13: scripted persona session whose next reply is pre-filled and whose inputs are locked
    )
    free_try: list[dict[str, Any]] | None = (
        None  # free-try lobby messages: string-table keys, bank data (no text)
    )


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


def _freetry(request: Request) -> FreeTry:
    ft: FreeTry = request.app.state.freetry
    return ft


def _curriculum(request: Request) -> Curriculum:
    cur: Curriculum = request.app.state.curriculum
    return cur


def _sse(event: str, data: dict[str, Any]) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


def _autofill_on(request: Request, persona_id: str | None) -> bool:
    """O13 applies to persona sessions of the scripted mock only, never free practice or a real provider."""
    return (
        persona_id is not None
        and _provider(request).is_scripted
        and bool(getattr(request.app.state.config, "demo_autofill", False))
    )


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
    lobby: list[dict[str, Any]] | None = None
    if pid is not None:
        opening = _agent(request).open(s.tutor, pid, s.grade, s.track, s.lang)
    else:  # free try starts in the LOBBY (spec O-10): welcome and an offer, never the persona script
        opening = ""
        lobby = [m.to_json() for m in _freetry(request).start(s.tutor, s.free, s.grade, s.track, s.lang)]
    log_event("session_created", grade=s.grade, track=s.track, lang=s.lang, scripted_persona=pid is not None)
    return SessionOut(
        session_id=s.id,
        grade=s.grade,
        track=s.track,
        lang=s.lang,
        scripted=provider.is_scripted,
        opening=opening,
        persona_id=pid,
        autofill=_autofill_on(request, pid),
        free_try=lobby,
    )


@router.get("/sessions/{sid}/next-reply")
def next_reply(sid: str, request: Request, lang: Lang | None = None) -> Response:
    """O13: the persona's next scripted student reply for the presenter's read-only text box, plus the deliberate-mistake cue.
    A read of script data (no cursor move, no event, no telemetry, no log); `reply` is null once the script is over. The text
    reaches the transcript only when the presenter presses send, as an ordinary turn. 404 outside an autofill session."""
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    if not _autofill_on(request, session.persona_id) or session.persona_id is None:
        raise HTTPException(status_code=404, detail="no_autofill")
    reply = _agent(request).next_reply(session.tutor, session.persona_id, lang or session.lang)
    return JSONResponse({"reply": reply}, headers={"Cache-Control": "no-store"})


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


Operand = Annotated[str, Field(max_length=8, pattern=r"^(-?\d{1,2}(/\d{1,2})?|(\d{1,2}(/\d{1,2})?)?[a-z])$")]


class StepIn(BaseModel):
    """One equation-balancer step: the transient `answer` of a `step_completed` event (spec section 3). No current-equation
    field exists, so a forged state cannot be sent."""

    model_config = ConfigDict(extra="forbid")
    op: Literal[
        "add",
        "subtract",
        "multiply",
        "divide",
        "add_equations",
        "subtract_equations",
        "substitute",
        "simplify",
    ]
    operand: Operand | None = None
    target: Literal["both", "left", "right"] | None = None
    eq: int = Field(ge=1, le=14)
    eq2: int | None = Field(default=None, ge=1, le=14)


Value = Annotated[str, Field(max_length=10, pattern=r"^-?\d{1,4}(/\d{1,4})?$")]
Letter = Annotated[str, Field(pattern=r"^[a-z]$")]
Vertex = Annotated[str, Field(pattern=r"^[A-Z]$")]
SideKey = Annotated[str, Field(pattern=r"^[A-Z]{2}$")]


class QuizAnswer(BaseModel):
    """One committed artifact answer. A quiz selection is an opaque option token issued for this artifact; free text is 200
    chars max. A number-line answer is `boundary`, `closed` and `direction`; a function-grapher answer is `handles` (0 to 2
    coordinate pairs) or `point`; `reset` and `interaction` (function grapher only) carry nothing."""

    model_config = ConfigDict(extra="forbid")
    kind: Literal["answer_submitted", "reset", "interaction", "step_completed"]
    option_id: str | None = Field(default=None, pattern=r"^o_[0-9a-f]{6}$")
    answer: str | None = Field(default=None, max_length=200)
    boundary: StrictInt | StrictFloat | None = Field(default=None, ge=-100, le=100, allow_inf_nan=False)
    closed: StrictBool | None = None
    direction: Literal["smaller", "larger"] | None = None
    handles: list[tuple[Coord, Coord]] | None = Field(default=None, max_length=2)
    point: tuple[Coord, Coord] | None = None
    step: StepIn | None = None  # equation balancer: one `step_completed`
    values: dict[Letter, Value] | None = Field(
        default=None, max_length=2
    )  # equation balancer final answer row
    roles: dict[SideKey, Literal["leg", "hypotenuse"]] | None = Field(
        default=None, max_length=3
    )  # geometry labelling: the role of each side
    pairs: list[tuple[Vertex, Vertex]] | None = Field(
        default=None, max_length=3
    )  # geometry pairing: vertex of the first triangle, vertex of the second


def _ends_pause(session: Session, agent: TutorAgent) -> None:
    """Any committed artifact event is student activity: the next long_pause can register again (ladder-config
    `signal_effects.resets_long_pause`). A scripted persona's signals live in its script."""
    if session.persona_id is None:
        agent.engine(session.tutor.track).end_pause(session.tutor)


@router.post("/sessions/{sid}/artifacts/{artifact_id}/render-failed")
def artifact_render_failed(sid: str, artifact_id: str, request: Request) -> Response:
    """The client could not draw a shown artifact and fell back to text (AC-20.4). No body: the template id comes from the
    server's own record of the artifact, so the event carries the template name and a reason code and never any content.
    Logged once per artifact; the teacher view shows one 'failed to render' row."""
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    art = session.artifacts.get(artifact_id)
    if art is None:
        raise HTTPException(status_code=404, detail="artifact_gone")
    if artifact_id not in session.render_failed:
        session.render_failed.add(artifact_id)
        template = next(m.TEMPLATE_ID for m, c in _ARTIFACT_CLASSES if isinstance(art, c))
        record(
            session.tutor.events,
            make_event(
                _curriculum(request).event_allow_list,
                "artifact_failed",
                {"template_id": template, "reason_code": "render_error"},
            ),
        )
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


_ARTIFACT_CLASSES = (
    (quick_quiz, quick_quiz.QuizArtifact),
    (number_line, number_line.NumberLineArtifact),
    (function_grapher, function_grapher.FunctionGrapherArtifact),
    (equation_balancer, equation_balancer.EquationBalancerArtifact),
    (geometry_construction, geometry_construction.GeometryConstructionArtifact),
)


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
        is_geometry = isinstance(art, geometry_construction.GeometryConstructionArtifact)
        if (
            not isinstance(art, equation_balancer.EquationBalancerArtifact)
            and not is_geometry
            and (body.step is not None or body.values is not None or body.kind == "step_completed")
        ):
            raise ArtifactError("params_invalid")  # steps and value rows belong to the equation balancer only
        if not is_geometry and (body.roles is not None or body.pairs is not None):
            raise ArtifactError("params_invalid")  # roles and pairs belong to the geometry figure only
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
        elif isinstance(art, equation_balancer.EquationBalancerArtifact):
            return _balancer_answer(session, art, body, agent, allow)
        elif isinstance(art, geometry_construction.GeometryConstructionArtifact):
            return _geometry_answer(session, art, body, agent, allow)
        elif body.kind in ("interaction", "step_completed"):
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


def _balancer_answer(
    session: Session,
    art: equation_balancer.EquationBalancerArtifact,
    body: QuizAnswer,
    agent: TutorAgent,
    allow: dict[str, frozenset[str]],
) -> Response:
    """The equation-balancer branch of the answer endpoint. A malformed or forbidden step is 422 `step_invalid` with no event.
    Ladder (spec section 6): every committed event ends the pause; a correct step or answer counts as a correct step, an
    incorrect answer feeds wrong_streak, a rejected step or a partial result does not."""
    headers = {"Cache-Control": "no-store"}
    if art.over_cap:  # event 61 onward: ignored, no error, no event
        return JSONResponse({"result": "none"}, headers=headers)
    try:
        if body.kind in ("interaction", "reset"):
            record(
                session.tutor.events,
                art.interaction(allow) if body.kind == "interaction" else art.reset(allow),
            )
            _ends_pause(session, agent)
            return JSONResponse(
                {"result": "none" if body.kind == "interaction" else "reset"}, headers=headers
            )
        if body.kind == "step_completed":
            if (
                body.step is None
                or any(
                    v is not None
                    for v in (body.option_id, body.answer, body.boundary, body.closed, body.direction)
                )
                or body.handles is not None
                or body.point is not None
                or body.values is not None
            ):
                raise ArtifactError("params_invalid")
            st = body.step
            result, applied, line, event = art.step(
                allow, step=equation_balancer.Step(st.op, st.operand, st.target, st.eq, st.eq2)
            )
            record(session.tutor.events, event)
            if session.persona_id is None:
                if result == "correct":
                    agent.engine(session.tutor.track).on_artifact_answer(session.tutor, True)
                else:
                    _ends_pause(session, agent)
            log_event("artifact_step", result=result)
            out: dict[str, Any] = {
                "result": result,
                "applied": applied,
                "line": {"n": line.n, "text": line.text} if line is not None else None,
                "locked": art.locked,
            }
            return JSONResponse(out, headers=headers)
        if (
            body.values is None
            or any(
                v is not None
                for v in (body.option_id, body.answer, body.boundary, body.closed, body.direction)
            )
            or body.handles is not None
            or body.point is not None
            or body.step is not None
        ):
            raise ArtifactError("params_invalid")
        result, event = art.submit(allow, values=body.values)
    except equation_balancer.StepInvalid:
        raise HTTPException(status_code=422, detail="step_invalid") from None
    except ArtifactError:
        raise HTTPException(status_code=422, detail="params_invalid") from None
    record(session.tutor.events, event)
    if session.persona_id is None:
        if result in ("correct", "incorrect"):
            agent.engine(session.tutor.track).on_artifact_answer(session.tutor, result == "correct")
        else:
            _ends_pause(session, agent)
    log_event("artifact_answer", result=result)
    return JSONResponse({"result": result}, headers=headers)


def _geometry_answer(
    session: Session,
    art: geometry_construction.GeometryConstructionArtifact,
    body: QuizAnswer,
    agent: TutorAgent,
    allow: dict[str, frozenset[str]],
) -> Response:
    """The geometry-construction branch of the answer endpoint. Ladder (spec section 5): `interaction`, `reset` and every
    committed answer end the pause; a `correct` answer counts as a correct step, `incorrect` (pairing, 0 right) feeds
    wrong_streak, `partial` does not. A malformed answer is 422 with no event."""
    headers = {"Cache-Control": "no-store"}
    if art.over_cap:  # event 61 onward: ignored, no error, no event
        return JSONResponse({"result": "none"}, headers=headers)
    others = (
        body.option_id,
        body.answer,
        body.boundary,
        body.closed,
        body.direction,
        body.handles,
        body.point,
    )
    try:
        if (
            any(v is not None for v in others)
            or body.step is not None
            or body.values is not None
            or body.kind == "step_completed"
        ):
            raise ArtifactError("params_invalid")
        if body.kind in ("interaction", "reset"):
            if body.roles is not None or body.pairs is not None:
                raise ArtifactError("params_invalid")
            if body.kind == "interaction" and art.interaction_capped:
                return JSONResponse({"result": "none"}, headers=headers)  # ignored: no event
            record(
                session.tutor.events,
                art.interaction(allow) if body.kind == "interaction" else art.reset(allow),
            )
            _ends_pause(session, agent)
            return JSONResponse(
                {"result": "none" if body.kind == "interaction" else "reset"}, headers=headers
            )
        if (body.roles is None) == (body.pairs is None):
            raise ArtifactError("params_invalid")  # exactly one of the two answer shapes
        if body.roles is not None:
            result, events = art.submit_roles(allow, roles=body.roles)
        else:
            result, events = art.submit_pairs(allow, pairs=body.pairs or [])
    except ArtifactError:
        raise HTTPException(status_code=422, detail="params_invalid") from None
    for event in events:
        record(session.tutor.events, event)
    if session.persona_id is None:
        if result in ("correct", "incorrect"):
            agent.engine(session.tutor.track).on_artifact_answer(session.tutor, result == "correct")
        else:
            _ends_pause(session, agent)
    log_event("artifact_answer", result=result)
    return JSONResponse({"result": result}, headers=headers)


def _artifact_part(
    session: Session, cur: Curriculum, persona_id: str | None, lang: str, spec: dict[str, Any]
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
    if template == equation_balancer.TEMPLATE_ID and spec.get("mode") not in (
        None,
        *equation_balancer.SUPPORTED_MODES,
    ):
        return None
    if template not in (
        quick_quiz.TEMPLATE_ID,
        number_line.TEMPLATE_ID,
        function_grapher.TEMPLATE_ID,
        equation_balancer.TEMPLATE_ID,
        geometry_construction.TEMPLATE_ID,
    ):
        return None
    state = session.tutor
    in_worked_example = state.mode == WORKED_EXAMPLE  # server-side session state only, never a request field
    try:
        item = cur.item(str(spec.get("from_problem", "")), persona_id)
        if template == geometry_construction.TEMPLATE_ID and not geometry_construction.eligible(
            item, spec.get("mode")
        ):
            return None  # a mode that is not built (a known scope cut): text only, never an artifact_failed event
        builders: dict[str, Callable[..., Any]] = {
            number_line.TEMPLATE_ID: number_line.build,
            function_grapher.TEMPLATE_ID: function_grapher.build,
            equation_balancer.TEMPLATE_ID: equation_balancer.build,
            geometry_construction.TEMPLATE_ID: geometry_construction.build,
        }
        build: Callable[..., Any] = builders.get(str(template), quick_quiz.build)
        extra: dict[str, Any] = {}
        if template == equation_balancer.TEMPLATE_ID:
            # the one-sided misconception is attached only when the catalog links it to this item's skill (spec section 5)
            linked = cur.misconceptions.get(equation_balancer.ONE_SIDED_MC, {}).get("skill_ids", [])
            if cur.item_skill(str(spec.get("from_problem", ""))) in linked:
                extra["one_sided_mc"] = equation_balancer.ONE_SIDED_MC
        art = build(
            item,
            lang,
            state.rung,
            mode=spec.get("mode"),
            worked_example=in_worked_example,
            **extra,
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


async def _live_nudge(
    live: LiveTutor, sid: str, item: Any, rung: int, verdict: str, body: TurnIn
) -> LiveResult:
    """One live-model call for a rung 1 or 2 nudge. Any failure becomes the friendly notice; counts only reach telemetry."""
    try:
        result = await live.nudge(sid, item, rung, verdict, body.text, body.lang)
    except Exception:  # noqa: BLE001 - never surface exception text; the planner's own nudge still follows
        result = LiveResult("fallback", notice=live.notice("fallback", body.lang), code="unexpected")
    if result.tokens:
        get_telemetry().model_call(result.tokens, result.cost_usd)  # numbers only
    if result.kind != "model":
        get_telemetry().error("live_" + (result.code or result.kind))
    log_event("live_turn", status=result.kind, code=result.code or "none")
    return result


@router.post("/sessions/{sid}/turns")
async def turn(sid: str, body: TurnIn, request: Request) -> StreamingResponse:
    session = _store(request).get(sid)
    if session is None:
        raise HTTPException(status_code=410, detail="session_gone")
    session.turns += 1
    provider = _provider(request)
    log_event("turn", n=session.turns, lang=body.lang)  # the student's text is never logged or stored
    agent = _agent(request)

    async def default_stream() -> AsyncIterator[bytes]:
        if body.trigger == "idle":
            agent.observe(
                session.tutor, "", True
            )  # the long-pause check-in carries no text; coded event only
            return
        # the matcher and planner are deterministic and call no model; the text is discarded inside this call
        ft = _freetry(request)
        live: LiveTutor | None = getattr(request.app.state, "live", None)
        item = (
            ft.open_item(session.free) if live is not None else None
        )  # taken before the turn: it may close the problem
        verdict = (
            ft.verdict(session.free, body.text) if item is not None else "none"
        )  # SymPy, before any model call
        msgs = ft.turn(session.tutor, session.free, body.text, body.lang)
        nudge_at = (
            next((i for i, m in enumerate(msgs) if m.key in NUDGE_KEYS), None) if item is not None else None
        )
        result: LiveResult | None = None
        if live is not None and item is not None and nudge_at is not None:
            result = await _live_nudge(live, sid, item, session.tutor.rung, verdict, body)
        for i, m in enumerate(msgs):
            if result is not None and i == nudge_at:
                yield _sse("message_start", {"kind": "tutor"})
                text = result.reply.message if result.reply is not None else result.notice
                async for tok in provider.stream_text(text):
                    yield _sse("token", {"t": tok})
                if result.reply is not None and live is not None and item is not None:
                    live.record_misconception(session.tutor, item, result.reply)
                    if result.reply.artifact_request is not None:
                        spec = {"template": result.reply.artifact_request.template, "from_problem": item.ref}
                        part = _artifact_part(session, _curriculum(request), item.persona_id, body.lang, spec)
                        if part is not None:
                            yield part
                    continue  # the model's wording replaces the planner's nudge
            if m.divider:
                yield _sse("divider", {"key": "checkDividerLabel"})
            yield _sse("free_try", m.to_json())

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
                n_tokens = 0
                async for tok in provider.stream_text(m.text):
                    n_tokens += 1
                    yield _sse("token", {"t": tok})
                get_telemetry().model_call(n_tokens)  # a count only; mock provider costs nothing
                if m.artifact:
                    part = _artifact_part(s, _curriculum(request), persona_id, body.lang, m.artifact)
                    if part is not None:
                        yield part
        except Exception:
            s.tutor = before
            raise

    async def body_stream() -> AsyncIterator[bytes]:
        try:
            with get_telemetry().turn(sid, body.lang, body.trigger or "text"):
                source = (
                    persona_stream(session, session.persona_id) if session.persona_id else default_stream()
                )
                async for chunk in source:
                    yield chunk
            yield _sse("done", {})
        except Exception as exc:  # noqa: BLE001 - surface a content-free error event, never exception text
            get_telemetry().error(type(exc).__name__)
            log_event("provider_error")
            yield _sse("error", {"key": "provider_error"})

    return StreamingResponse(
        body_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )


@router.post("/sessions/{sid}/end", status_code=204)
def end_session(sid: str, request: Request) -> Response:
    _store(request).end(sid)
    live: LiveTutor | None = getattr(request.app.state, "live", None)
    if live is not None:
        live.forget(sid)
    log_event("session_ended")
    return Response(status_code=204)
