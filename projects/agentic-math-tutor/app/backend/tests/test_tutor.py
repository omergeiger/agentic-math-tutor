"""Tutor agent on the scripted mock: persona selection, multi-message steps, {item:} resolution, C-9 divider, D9, D4, events."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import replace
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.api.loopback import LoopbackOnly
from amt.config import Config
from amt.curriculum.loader import Curriculum, CurriculumError
from amt.main import create_app
from amt.tutor.events import MAX_EVENTS_PER_SESSION, EventError, make_event, record
from amt.tutor.script import ScenarioBook, ScriptError

CFG = replace(Config(), mock_delay_ms=0)
SECRET = "SECRETSTUDENTTEXT-asdf"
PERSONAS = [
    p["id"]
    for p in yaml.safe_load(
        (CFG.curriculum_dir / f"v{CFG.curriculum_version}" / "personas.yaml").read_text(encoding="utf-8")
    )["personas"]
]  # derived from the persona data so a new persona does not break the suite


@pytest.fixture(scope="module")
def cur() -> Curriculum:
    return Curriculum(CFG.curriculum_dir, CFG.curriculum_version)


@pytest.fixture(scope="module")
def doc() -> dict[str, Any]:
    d = yaml.safe_load((CFG.data_dir / "mock_replies.yaml").read_text(encoding="utf-8"))
    assert isinstance(d, dict)
    return d


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(CFG))


def sse(text: str) -> list[tuple[str, dict[str, Any]]]:
    out = []
    for block in text.strip().split("\n\n"):
        if not block:
            continue
        lines = block.split("\n")
        out.append((lines[0].removeprefix("event: "), json.loads(lines[1].removeprefix("data: "))))
    return out


def bubbles(events: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """Fold a turn's SSE events into [{'kind', 'text', 'divider_before'}]."""
    out: list[dict[str, Any]] = []
    divider = False
    for name, data in events:
        if name == "divider":
            divider = True
        elif name == "message_start":
            out.append({"kind": data["kind"], "text": "", "divider_before": divider})
            divider = False
        elif name == "token":
            out[-1]["text"] += data["t"]
    return out


def start(client: TestClient, persona: str, **kw: Any) -> str:
    r = client.post("/api/sessions", json={"persona_id": persona, **kw})
    assert r.status_code == 200, r.text
    return str(r.json()["session_id"])


def turn(
    client: TestClient, sid: str, lang: str = "he", text: str = "x=1", **kw: Any
) -> list[tuple[str, dict[str, Any]]]:
    r = client.post(f"/api/sessions/{sid}/turns", json={"text": text, "lang": lang, **kw})
    assert r.status_code == 200
    ev = sse(r.text)
    assert ev[-1][0] in {"done", "error"}
    return ev


def events_of(client: TestClient, sid: str) -> list[dict[str, Any]]:
    return list(client.get(f"/api/sessions/{sid}/events").json()["events"])


# ---- Part A: bind, cache header ------------------------------------------------------------------------------------------
def test_remote_clients_are_refused_even_if_bound_wide() -> None:
    remote = TestClient(create_app(CFG), client=("203.0.113.9", 5555))
    assert remote.get("/api/health").status_code == 403
    assert TestClient(create_app(CFG), client=("127.0.0.1", 5555)).get("/api/health").status_code == 200
    assert TestClient(create_app(CFG), client=("::1", 5555)).get("/api/health").status_code == 200


@pytest.mark.anyio
async def test_loopback_middleware_closes_remote_websockets_and_passes_lifespan() -> None:
    sent: list[dict[str, Any]] = []
    called: list[str] = []

    async def inner(scope: Any, receive: Any, send: Any) -> None:
        called.append(scope["type"])

    async def receive() -> dict[str, Any]:
        return {}

    async def send(m: dict[str, Any]) -> None:
        sent.append(m)

    mw = LoopbackOnly(inner)
    await mw({"type": "websocket", "client": ("198.51.100.1", 1)}, receive, send)
    assert sent == [{"type": "websocket.close", "code": 1008}] and called == []
    await mw({"type": "lifespan"}, receive, send)
    await mw({"type": "http", "client": None}, receive, send)
    assert called == ["lifespan"]


def test_launcher_refuses_arguments_and_unsafe_config(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import amt.__main__ as launcher

    assert launcher.main(["--host", "0.0.0.0"]) == 2  # noqa: S104 - proves a command line cannot widen the bind
    monkeypatch.setenv("AMT_HOST", "0.0.0.0")  # noqa: S104
    assert launcher.main([]) == 2
    monkeypatch.delenv("AMT_HOST")
    monkeypatch.setenv("WEB_CONCURRENCY", "3")
    assert launcher.main([]) == 2
    assert "refusing to start" in capsys.readouterr().out


def test_launcher_passes_only_locked_values_to_uvicorn(monkeypatch: pytest.MonkeyPatch) -> None:
    import amt.__main__ as launcher

    seen: dict[str, Any] = {}
    monkeypatch.setattr(launcher.uvicorn, "run", lambda app, **kw: seen.update(kw))
    monkeypatch.delenv("AMT_HOST", raising=False)
    monkeypatch.delenv("WEB_CONCURRENCY", raising=False)
    assert launcher.main([]) == 0
    assert seen == {"host": "127.0.0.1", "port": 8000, "workers": 1, "access_log": False}


def test_session_create_is_not_cacheable(client: TestClient) -> None:
    r = client.post("/api/sessions", json={})
    assert r.headers["cache-control"] == "no-store"
    assert client.post("/api/sessions", json={"persona_id": "P01"}).headers["cache-control"] == "no-store"


# ---- scripts ---------------------------------------------------------------------------------------------------------------
def test_all_persona_scripts_load_and_resolve_in_both_languages(cur: Curriculum, doc: dict[str, Any]) -> None:
    book = ScenarioBook(doc, cur)
    assert book.persona_ids() == PERSONAS
    for pid in PERSONAS:
        for lang in ("he", "en"):
            assert "{item:" not in book.opening(pid, lang)
            n = 1
            while (step := book.step(pid, n, lang)) is not None:
                for m in step.messages:
                    assert not re.search(r"\{(term|item|problem)", m.text)
                    assert not re.search(r"\brung\b|MC-", m.text, re.I)
                    if m.kind == "check_question":  # the divider is the only cue (wireframe review C-9)
                        assert not re.search(r"\bcheck\b|\btest\b|בדיקה|מבחן", m.text, re.I)
                n += 1
            assert n > 3


def test_item_placeholders_resolve_from_bank_and_persona_inline_items(
    cur: Curriculum, doc: dict[str, Any]
) -> None:
    book = ScenarioBook(doc, cur)
    # P01 step 2 check question is the persona's inline item; P08 step 1 uses a bank item.
    assert "$x + 4 = 9$" in book.step("P01", 2, "en").messages[-1].text  # type: ignore[union-attr]
    assert book.step("P08", 1, "he").messages[0].text.count("$") >= 4  # type: ignore[union-attr]
    assert cur.item_statement("prob-rt-c5", "en") in book.step("P08", 1, "en").messages[0].text  # type: ignore[union-attr]
    with pytest.raises(CurriculumError):
        cur.item_statement("pinline-p01-check", "en")  # persona items are not global
    with pytest.raises(CurriculumError):
        cur.persona_opening("P99", "he")


def mutated(doc: dict[str, Any], fn: Any) -> dict[str, Any]:
    d = copy.deepcopy(doc)
    fn(d)
    return d


def sc(d: dict[str, Any], pid: str) -> dict[str, Any]:
    return next(s for s in d["scenarios"] if s["persona_id"] == pid)


@pytest.mark.parametrize(
    ("persona", "edit", "needle"),
    [
        ("P01", lambda s: s["steps"][1]["messages"].pop(), "check question"),  # D9 3b missing after success
        (
            "P05",
            lambda s: s["steps"][7]["messages"].pop(),
            "check question",
        ),  # no check after the full solution
        ("P07", lambda s: s["steps"][0]["messages"].pop(), "check question"),  # D4 follow-up is the check
        (
            "P01",
            lambda s: s["steps"][1]["messages"].append(dict(s["steps"][1]["messages"][0])),
            "last message",
        ),
        ("P01", lambda s: s["steps"][0].update(rung_after=3), "skips the ladder"),
        ("P01", lambda s: s["steps"][0].update(rung_after=9), "out of range"),
        ("P03", lambda s: s["steps"][0]["messages"][0].update(kind="stepping_stone"), "rung 3"),
        ("P01", lambda s: s["steps"][0]["messages"][0].update(kind="hint"), "unknown message kind"),
        (
            "P02",
            lambda s: s["steps"][1]["messages"][0]["artifact"].update(mode="show_solution"),
            "before rung 4",
        ),
        ("P01", lambda s: s["steps"][0]["messages"][0].update(he="{term:made-up}"), "made-up"),
        ("P01", lambda s: s["steps"][1]["messages"][1].update(en="{item:nope}"), "nope"),
    ],
)
def test_script_rules_are_enforced_at_load(
    cur: Curriculum, doc: dict[str, Any], persona: str, edit: Any, needle: str
) -> None:
    bad = mutated(doc, lambda d: edit(sc(d, persona)))
    with pytest.raises(ScriptError, match=needle):
        ScenarioBook(bad, cur)


def test_unknown_persona_scenario_is_refused(cur: Curriculum, doc: dict[str, Any]) -> None:
    bad = mutated(doc, lambda d: sc(d, "P01").update(persona_id="P77"))
    with pytest.raises(ScriptError, match="unknown persona"):
        ScenarioBook(bad, cur)


# ---- selection, multi-message, divider -------------------------------------------------------------------------------------
def test_persona_selects_its_own_script_grade_track_and_language(client: TestClient) -> None:
    r = client.post("/api/sessions", json={"persona_id": "P05"}).json()
    assert (r["grade"], r["track"], r["lang"], r["persona_id"]) == (8, "standard", "en", "P05")
    assert "x" in r["opening"] and "{" not in r["opening"]
    r2 = client.post("/api/sessions", json={"persona_id": "P02"}).json()
    assert (r2["grade"], r2["track"], r2["lang"]) == (7, "basic", "he")
    assert r["opening"] != r2["opening"]
    first = lambda pid, lang: bubbles(turn(client, start(client, pid, lang=lang), lang))[0]["text"]  # noqa: E731
    assert first("P01", "en") != first("P02", "en")
    assert first("P01", "he") != first("P01", "en")  # follows the turn language


def test_without_a_persona_the_persona_script_is_not_used(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    ev = turn(client, sid, "en")
    assert {e for e, _ in ev} == {
        "free_try",
        "done",
    }  # free try is routed by the matcher: no persona script, no token stream


def test_unknown_or_malformed_persona_is_refused(client: TestClient) -> None:
    assert client.post("/api/sessions", json={"persona_id": "P99"}).status_code == 422
    assert client.post("/api/sessions", json={"persona_id": "../x"}).status_code == 422


def test_personas_endpoint_lists_scripted_synthetic_personas(client: TestClient) -> None:
    r = client.get("/api/personas")
    assert r.headers["cache-control"] == "no-store"
    rows = r.json()["personas"]
    assert [p["id"] for p in rows] == PERSONAS
    assert set(rows[0]) == {"id", "label", "grade", "track", "lang"}


def test_personas_endpoint_exposes_free_try_options_and_scripted_flag(client: TestClient) -> None:
    j = client.get("/api/personas").json()
    assert j["options"]["tracks"] == ["basic", "standard", "advanced"]
    assert {7, 8, 9} <= set(j["options"]["grades"])
    assert j["options"]["languages"] == ["he", "en"]
    assert j["scripted"] is True  # tests run on the mock provider
    assert set(j) == {"personas", "options", "scripted"}  # no free-text or identifying field


def test_multi_message_step_streams_bubbles_in_order_with_the_c9_divider(client: TestClient) -> None:
    sid = start(client, "P01")
    turn(client, sid)  # step 1
    ev = turn(client, sid)  # step 2: acknowledgement, then the check question
    names = [e for e, _ in ev]
    assert names.count("message_start") == 2
    assert names.index("divider") < names.index("message_start", names.index("divider"))
    assert ev[names.index("divider")][1] == {"key": "checkDividerLabel"}
    b = bubbles(ev)
    assert [m["kind"] for m in b] == ["tutor", "check_question"]
    assert [m["divider_before"] for m in b] == [False, True]
    assert "$x + 4 = 9$" in b[1]["text"]  # {item:...} resolved from the persona's inline item
    assert "7" in b[0]["text"]
    # the divider is the only cue: no bubble says check or test
    assert not re.search(r"בדיקה|מבחן|check|test", b[1]["text"], re.I)


def test_divider_precedes_every_check_question_for_every_persona(client: TestClient) -> None:
    for pid in PERSONAS:
        sid = start(client, pid)
        for _ in range(12):
            ev = turn(client, sid)
            if not [e for e, _ in ev if e == "message_start"]:
                break
            for i, (name, data) in enumerate(ev):
                if name == "message_start" and data["kind"] == "check_question":
                    assert ev[i - 1][0] == "divider", pid
                elif name == "divider":
                    assert ev[i + 1][1]["kind"] == "check_question", pid


def test_streamed_text_has_no_internal_names(client: TestClient) -> None:
    for pid in PERSONAS:
        sid = start(client, pid)
        for _ in range(12):
            for m in bubbles(turn(client, sid)):
                assert not re.search(r"\brung\b|MC-|signal_id|worked_example|escalat", m["text"], re.I), pid


# ---- ladder: P05 (full ladder with stepping stone, rung 4, check) ----------------------------------------------------------
def test_p05_walks_the_full_ladder_and_poses_the_check_after_the_full_solution(client: TestClient) -> None:
    sid = start(client, "P05")
    kinds, rungs = [], []
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    for _ in range(9):
        kinds.append([m["kind"] for m in bubbles(turn(client, sid, "en"))])
        rungs.append(sess.tutor.rung)
    assert rungs == [1, 2, 2, 2, 3, 2, 2, 4, 1]
    assert kinds[4] == ["stepping_stone"]  # 3a
    assert kinds[7] == ["tutor", "check_question"]  # full solution, then 3b
    ev = events_of(client, sid)
    transitions = [(e["from"], e["to"]) for e in ev if e["event"] == "rung_transition"]
    assert (1, 2) in transitions and (2, 4) in transitions
    assert [e for e in ev if e["event"] == "stepping_stone"]
    assert {e["event"] for e in ev} >= {
        "problem_started",
        "rung_transition",
        "artifact_shown",
        "check_question",
    }


def test_no_final_answer_before_rung_four_in_p05(client: TestClient) -> None:
    sid = start(client, "P05")
    for n in range(1, 10):
        text = " ".join(m["text"] for m in bubbles(turn(client, sid, "en")))
        if n < 8:
            assert not re.search(r"x\s*<\s*-\s*3", text), n
        if n == 8:
            assert re.search(r"x\s*<\s*-\s*3", text)


def test_check_after_success_state_tracks_the_pending_check(client: TestClient) -> None:
    sid = start(client, "P01")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    turn(client, sid)
    assert sess.tutor.check_pending is False
    turn(client, sid)  # solved alone: the check question was posed
    assert sess.tutor.check_pending is True
    turn(client, sid)  # the student answers it
    assert sess.tutor.check_pending is False


# ---- D4 worked-example mode --------------------------------------------------------------------------------------------------
def test_worked_example_mode_p07_stays_in_mode_with_the_followup_as_the_check(client: TestClient) -> None:
    sid = start(client, "P07")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    b = bubbles(turn(client, sid))
    assert sess.tutor.mode == "worked_example"
    assert [m["kind"] for m in b] == ["tutor", "check_question"] and b[1]["divider_before"]
    assert "$$" in b[0]["text"] and "{" not in b[0]["text"]  # a solved example of a different problem
    turn(client, sid)
    assert sess.tutor.mode == "worked_example"
    names = [e["event"] for e in events_of(client, sid)]
    assert "mode_switch" in names and "worked_example_shown" in names and "followup_result" in names


def test_worked_example_mode_p08_returns_to_the_ladder_after_two_failed_followups(client: TestClient) -> None:
    sid = start(client, "P08")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    turn(client, sid)
    turn(client, sid)
    assert sess.tutor.mode == "worked_example"
    assert sess.tutor.rung == 2
    b = bubbles(turn(client, sid))
    assert sess.tutor.mode == "ladder" and sess.tutor.rung == 2  # mode_return, guided step, one message
    assert [m["kind"] for m in b] == ["tutor"]
    assert "mode_return" in [e["event"] for e in events_of(client, sid)]


def test_p03_help_request_never_reaches_rung_four(client: TestClient) -> None:
    sid = start(client, "P03")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    seen = []
    turn(client, sid)
    turn(client, sid, trigger="idle", text="")  # long pause check-in
    seen.append(sess.tutor.rung)
    turn(client, sid)  # the help request
    seen.append(sess.tutor.rung)
    assert seen == [1, 2]


# ---- idle trigger, script end, retry --------------------------------------------------------------------------------------------
def test_idle_check_in_is_served_only_when_due_and_a_normal_turn_skips_it(client: TestClient) -> None:
    sid = start(client, "P03")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert [e for e, _ in turn(client, sid, trigger="idle", text="")] == [
        "done"
    ]  # not due: nothing said, cursor kept
    assert sess.tutor.cursor == 1
    turn(client, sid)
    check_in = bubbles(turn(client, sid, trigger="idle", text=""))
    assert len(check_in) == 1 and sess.tutor.cursor == 3
    # a second session where the student answers instead of waiting: the idle step is skipped, not replayed
    sid2 = start(client, "P03")
    s2 = client.app.state.store.get(sid2)  # type: ignore[attr-defined]
    turn(client, sid2)
    b = bubbles(turn(client, sid2))
    assert s2.tutor.cursor == 4 and b[0]["text"] != check_in[0]["text"]


def test_text_is_required_unless_idle(client: TestClient) -> None:
    sid = start(client, "P01")
    assert client.post(f"/api/sessions/{sid}/turns", json={"text": "  ", "lang": "he"}).status_code == 422
    assert client.post(f"/api/sessions/{sid}/turns", json={"lang": "he"}).status_code == 422
    assert client.post(f"/api/sessions/{sid}/turns", json={"lang": "he", "trigger": "nap"}).status_code == 422


def test_script_end_is_reported_without_inventing_content(client: TestClient) -> None:
    sid = start(client, "P01")
    for _ in range(3):
        turn(client, sid)
    ev = turn(client, sid)
    assert [e for e, _ in ev] == ["scripted_end", "done"]


def test_a_failed_turn_does_not_advance_the_script(client: TestClient) -> None:
    sid = start(client, "P01")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    provider = client.app.state.provider  # type: ignore[attr-defined]
    good = provider.stream_text

    async def boom(text: str):  # type: ignore[no-untyped-def]
        raise RuntimeError(SECRET)
        yield ""

    provider.stream_text = boom
    ev = turn(client, sid)
    assert ev[-1] == ("error", {"key": "provider_error"})
    assert sess.tutor.cursor == 1 and sess.tutor.events[-1]["event"] == "problem_started"
    provider.stream_text = good
    assert turn(client, sid)[-1][0] == "done" and sess.tutor.cursor == 2  # the retry gets the same step


# ---- events carry no content ------------------------------------------------------------------------------------------------------
def test_events_are_allow_listed_and_coded(client: TestClient, cur: Curriculum) -> None:
    allow = cur.event_allow_list
    for pid in PERSONAS:
        sid = start(client, pid)
        for _ in range(12):
            turn(client, sid, text=SECRET)
        ev = events_of(client, sid)
        assert ev[0]["event"] == "problem_started" and ev[0]["problem_seq"] == 1
        for e in ev:
            assert e["event"] in allow
            assert set(e) - {"event"} <= allow[e["event"]]
            assert SECRET not in json.dumps(e)
            for v in e.values():
                assert not (isinstance(v, str) and re.search(r"\s", v))


def test_student_text_reaches_neither_events_nor_session_state(client: TestClient) -> None:
    sid = start(client, "P02")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    for _ in range(4):
        r = client.post(f"/api/sessions/{sid}/turns", json={"text": SECRET, "lang": "he"})
        assert SECRET not in r.text
    assert SECRET not in repr(vars(sess)) and SECRET not in json.dumps(events_of(client, sid))


def test_event_rules_reject_free_text_and_unknown_names(cur: Curriculum) -> None:
    allow = cur.event_allow_list
    assert make_event(allow, "signal", {"signal_id": "wrong_streak", "counter_value": 2}) == {
        "event": "signal",
        "signal_id": "wrong_streak",
        "counter_value": 2,
    }
    assert make_event(
        allow, "rung_transition", {"from": 1, "to": 2, "trigger_signal_ids_include": ["help_request"]}
    )["trigger_signal_ids"] == ["help_request"]
    for bad in (
        ("signal", {"signal_id": "my name is Dana"}),  # free text
        ("signal", {"signal_id": "שלום"}),  # Hebrew text is not a coded token
        ("signal", {"signal_id": "x" * 65}),
        ("signal", {"message": "hi"}),  # field not on the allow-list
        ("chat_message", {}),  # event not on the allow-list
        ("signal", {"signal_id": {"nested": "x"}}),
    ):
        with pytest.raises(EventError):
            make_event(allow, *bad)
    assert make_event(allow, "preference_stated", {"preference_type": None}) == {
        "event": "preference_stated",
        "preference_type": None,
    }


def test_event_list_is_bounded() -> None:
    events: list[dict[str, Any]] = []
    for i in range(MAX_EVENTS_PER_SESSION + 25):
        record(events, {"event": "signal", "counter_value": i})
    assert (
        len(events) == MAX_EVENTS_PER_SESSION and events[-1]["counter_value"] == MAX_EVENTS_PER_SESSION + 24
    )


def test_events_endpoint_requires_a_live_session(client: TestClient) -> None:
    assert client.get("/api/sessions/" + "0" * 32 + "/events").status_code == 410
    sid = start(client, "P01")
    r = client.get(f"/api/sessions/{sid}/events")
    assert r.headers["cache-control"] == "no-store"
    client.post(f"/api/sessions/{sid}/end")
    assert client.get(f"/api/sessions/{sid}/events").status_code == 410


def test_no_content_in_logs_on_a_persona_session(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    with caplog.at_level(logging.DEBUG):
        sid = start(client, "P01")
        turn(client, sid, text=SECRET)
        turn(client, sid, text=SECRET)
    assert SECRET not in caplog.text and sid not in caplog.text.replace("/api/sessions/" + sid, "")


# ---- cycle 20: QA defects D-S2-02, 04, 05, 06, 07, 08, 10, 11 and the P08 close scoring -------------------------------------
def _play(persona: str, lang: str = "en", turns: int = 9) -> tuple[Any, str]:
    app = create_app(CFG)
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": persona, "lang": lang}).json()["session_id"]
    for _ in range(turns):
        c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": lang})
    return app, sid


def test_new_problem_after_the_return_is_logged_with_the_next_seq() -> None:
    app, sid = _play("P08")
    started = [e for e in app.state.store.get(sid).tutor.events if e["event"] == "problem_started"]
    assert [e["problem_seq"] for e in started] == [1, 2]
    assert started[1]["track"] == "basic" and started[1]["grade"] == 8


def test_check_role_followup_close_is_not_a_closed_main_problem() -> None:
    app, sid = _play("P08")
    tutor = app.state.store.get(sid).tutor
    assert tutor.closed_problems == [{"outcome": "solved_guided", "role": "check"}]
    assert app.state.agent.mastery_closed(tutor) == []  # counts_problem_roles: [main]
    closed = [e for e in tutor.events if e["event"] == "problem_closed"]
    assert [e["role"] for e in closed] == ["check"]  # v0.6: the role is an event field, read by consumers


def test_a_main_problem_close_counts_for_mastery() -> None:
    app, sid = _play("P01")
    assert [p["role"] for p in app.state.agent.mastery_closed(app.state.store.get(sid).tutor)] == ["main"]


def test_p08_escalation_carries_followup_fail_and_a_new_problem_is_not_a_de_escalation() -> None:
    app, sid = _play("P08")
    moves = [e for e in app.state.store.get(sid).tutor.events if e["event"] == "rung_transition"]
    assert [(e["from"], e["to"], e["trigger_signal_ids"]) for e in moves] == [
        (1, 2, ["followup_fail"]),
    ]  # the next problem starts at rung 1 with problem_started only (v0.6)


def test_full_solution_logs_four_to_three_immediately_then_the_check_starts_at_rung_one() -> None:
    app, sid = _play("P05")
    moves = [
        (e["from"], e["to"]) for e in app.state.store.get(sid).tutor.events if e["event"] == "rung_transition"
    ]
    assert moves[-3:] == [(2, 4), (4, 3), (3, 1)]


def test_worked_example_event_is_logged_in_the_turn_that_shows_the_example() -> None:
    app = create_app(CFG)
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": "P07", "lang": "en"}).json()["session_id"]
    c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"})
    c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"})  # shows example 2
    shown = [e for e in app.state.store.get(sid).tutor.events if e["event"] == "worked_example_shown"]
    assert [e["seq"] for e in shown] == [1, 2]


def test_loader_rejects_rung_four_without_entry_conditions(doc: dict[str, Any], cur: Curriculum) -> None:
    bad = copy.deepcopy(doc)
    sc = next(s for s in bad["scenarios"] if s["persona_id"] == "P03")
    next(s for s in sc["steps"] if s["after_turn"] == 4)["rung_after"] = 4
    with pytest.raises(ScriptError, match="rung 4"):
        ScenarioBook(bad, cur)


def test_loader_rejects_rung_four_without_a_trigger_or_with_a_resolved_stone(
    doc: dict[str, Any], cur: Curriculum
) -> None:
    bad = copy.deepcopy(doc)
    sc = next(s for s in bad["scenarios"] if s["persona_id"] == "P05")
    last = max(sc["steps"], key=lambda s: int(s["after_turn"]) if s["rung_after"] == 4 else -1)
    last["events"] = [{"event": "problem_closed", "fields": {"outcome": "shown_solution", "role": "main"}}]
    with pytest.raises(ScriptError, match="trigger"):
        ScenarioBook(bad, cur)
    stone = copy.deepcopy(doc)
    sc = next(s for s in stone["scenarios"] if s["persona_id"] == "P05")
    for step in sc["steps"]:
        step["events"] = [
            {
                "event": e["event"],
                "fields": {
                    **e.get("fields", {}),
                    **({"outcome": "resolved"} if e["event"] == "stepping_stone" else {}),
                },
            }
            for e in ScenarioBook(doc, cur).step("P05", int(step["after_turn"]), "en").expect  # type: ignore[union-attr]
            for e in [{"event": e["event"], "fields": {k: v for k, v in e.items() if k != "event"}}]
        ]
    with pytest.raises(ScriptError, match="stepping stone"):
        ScenarioBook(stone, cur)


def test_launcher_refuses_an_unsafe_config_cleanly(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from amt.__main__ import main

    monkeypatch.setenv("AMT_HOST", "0.0.0.0")  # noqa: S104
    assert main([]) == 2
    assert "refusing to start" in capsys.readouterr().out


def test_importing_amt_main_builds_no_app(monkeypatch: pytest.MonkeyPatch) -> None:
    import amt.main as m

    monkeypatch.setenv("AMT_HOST", "0.0.0.0")  # noqa: S104
    with pytest.raises(Exception, match="loopback"):
        _ = m.app  # built lazily on first access, so the import itself never raises
    with pytest.raises(AttributeError):
        _ = m.nope


def test_create_app_turns_the_uvicorn_access_log_off() -> None:
    import logging

    logger = logging.getLogger("uvicorn.access")
    logger.disabled = False
    create_app(CFG)
    assert logger.disabled


def test_english_display_drops_glossary_notes_and_unit_powers_sit_in_math(cur: Curriculum) -> None:
    for term_id in ("height", "leg", "base"):
        assert "(" not in cur.term(term_id, "en")
    assert cur.term("height", "en") == "height"
    stmt = cur.item_statement("pinline-p09-a", "en", "P09")
    assert "cm$^2$" in stmt and "cm^2" not in stmt.replace("cm$^2$", "")
    assert cur.term("height", "he") == cur.terms["height"].he  # Hebrew is untouched


# ---- D-G44-07: restart_after_return and derived threshold_adjusted ------------------------------------------------------------
def _p08_returned(client: TestClient) -> tuple[Any, Any]:
    sid = start(client, "P08")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    for _ in range(3):
        turn(client, sid)
    assert sess.tutor.mode == "ladder"  # mode_return after the second consecutive failed follow-up
    return sess.tutor, client.app.state.agent  # type: ignore[attr-defined]


def test_return_is_for_the_rest_of_the_session_without_a_later_success(client: TestClient) -> None:
    state, agent = _p08_returned(client)
    assert state.returned_at is not None
    assert agent.worked_example_allowed(state) is False
    assert (
        agent.enter_worked_example(state) is False and state.mode == "ladder"
    )  # restatement alone is not enough
    assert state.restart_used is False


def test_restart_after_return_is_allowed_once_after_a_later_success(client: TestClient) -> None:
    state, agent = _p08_returned(client)
    state.closed_problems.append({"outcome": "solved_alone", "role": "main"})
    assert agent.enter_worked_example(state) is True and state.mode == "worked_example"
    assert state.restart_used is True and state.returned_at is None
    # the mode returns a second time: a later success does not buy a second restart
    state.mode, state.returned_at = "ladder", len(state.closed_problems)
    state.closed_problems.append({"outcome": "solved_alone", "role": "main"})
    assert agent.enter_worked_example(state) is False and state.mode == "ladder"


@pytest.mark.parametrize(
    "later", [{"outcome": "solved_alone", "role": "check"}, {"outcome": "not_solved", "role": "main"}]
)
def test_only_a_solved_main_problem_counts_as_the_later_success(
    client: TestClient, later: dict[str, str]
) -> None:
    state, agent = _p08_returned(client)
    state.closed_problems.append(later)
    assert agent.worked_example_allowed(state) is False


def test_free_try_restatement_after_return_needs_a_later_success(client: TestClient) -> None:
    state, agent = _p08_returned(client)
    assert agent.enter_worked_example(state) is False
    state.closed_problems.append({"outcome": "solved_guided", "role": "main"})
    assert agent.enter_worked_example(state) is True


def test_threshold_adjusted_is_derived_from_state_not_the_script(client: TestClient) -> None:
    sid = start(client, "P04")
    sess = client.app.state.store.get(sid)  # type: ignore[attr-defined]
    agent = client.app.state.agent  # type: ignore[attr-defined]
    state = sess.tutor
    turn(client, sid)
    adj = [e for e in events_of(client, sid) if e["event"] == "threshold_adjusted"]
    assert [(e["parameter"], e["old"], e["new"], e["cause"]) for e in adj] == [
        ("long_pause_s", 90, 150, "stated_preference"),
        ("wrong_streak", 2, 3, "stated_preference"),
    ]
    assert state.thresholds == {"long_pause_s": 150, "wrong_streak": 3}
    assert agent.threshold(state, "wrong_streak") == 3 and agent.threshold(state, "min_guided_steps") == 3


def test_threshold_adjusted_ignores_scripted_old_and_clamps_to_ranges(client: TestClient) -> None:
    agent = client.app.state.agent  # type: ignore[attr-defined]
    state = client.app.state.store.get(start(client, "P01")).tutor  # type: ignore[attr-defined]
    state.thresholds["wrong_streak"] = 3
    ev = {"event": "threshold_adjusted", "parameter": "wrong_streak", "old": 99, "new": 99, "cause": "track"}
    out = agent.adjust_threshold(state, ev)
    assert (out["old"], out["new"]) == (3, 3)  # old from state; new clamped to ranges [2, 3]
    hints = agent.adjust_threshold(state, ev, preference="hints_sooner")
    assert (hints["old"], hints["new"]) == (3, 2)  # hints_sooner target, then state follows
    assert state.thresholds["wrong_streak"] == 2
    with pytest.raises(ValueError):
        agent.adjust_threshold(state, {**ev, "new": "soon"})


def test_a_lowered_wrong_streak_threshold_escalates_sooner(client: TestClient) -> None:
    agent = client.app.state.agent  # type: ignore[attr-defined]
    state = client.app.state.store.get(start(client, "P01")).tutor  # type: ignore[attr-defined]
    eng = agent.engine(state.track)
    state.signals.wrong_streak = 2
    assert eng.to_rung_2_triggers(state) == ["wrong_streak"]
    state.thresholds["wrong_streak"] = 3  # try_alone raised it
    assert eng.to_rung_2_triggers(state) == []
