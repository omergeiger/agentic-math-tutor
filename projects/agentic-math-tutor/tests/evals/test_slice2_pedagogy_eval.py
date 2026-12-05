"""Slice 2 pedagogical eval: all synthetic persona scenarios, both UI languages, on the mock provider.

Independent of the developer's tests: the student turns come from curriculum/v0.9/personas.yaml (QA reads the persona file, not
the script), the checks follow loop-plugin:escalation-ladder, and the "final answer" oracles below are written by QA per persona.
Synthetic personas and sentinel strings only (loop-plugin:minors-privacy rule 8).

Run: uv run --project app/backend pytest -c app/backend/pyproject.toml tests/evals --no-cov
Tests marked xfail(strict=True) document an open defect (D-S2-xx in tests/reports/slice2-tutor-ladder-gate.md); when the
defect is fixed the strict xfail turns the run red so the marker gets removed.
"""

from __future__ import annotations

import json
import logging
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
import uvicorn
import yaml
from amt.config import PINNED_CURRICULUM_VERSION, load_config
from amt.main import create_app
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
CUR = ROOT / "curriculum" / "v0.9"
PERSONAS: list[dict[str, Any]] = yaml.safe_load(
    (CUR / "personas.yaml").read_text(encoding="utf-8")
)["personas"]
LADDER: dict[str, Any] = yaml.safe_load(
    (CUR / "ladder-config.yaml").read_text(encoding="utf-8")
)
IDS = [p["id"] for p in PERSONAS]
LANGS = ["he", "en"]
CANARY = "CANARY-דנה-כהן-0521234567-dana@example.test"
TOKEN = re.compile(r"^[A-Za-z0-9_.:-]{0,64}$")

# QA's own oracle for the problem's final answer, per persona (what must not be revealed before rung 4 or D4 mode).
FINAL_ANSWER = {
    "P01": r"x\s*=\s*7(?!\d)",
    "P02": r"(?<![\d.])8(?!\d)",
    "P03": r"(?<![\d.])5(?!\d)",
    "P04": r"x\s*=\s*3(?!\d)",
    "P05": r"x\s*<\s*-\s*3(?!\d)",
    "P06": r"(?<![\d.])30(?!\d)",
    "P07": r"4x\s*\+\s*4",
    "P08": r"(?<![\d.])12(?!\d)",
    "P09": r"(?<![\d.])40(?!\d)",
    # v0.9 personas (the module replays the v0.9 file since cycle 56)
    "P10": r"(?<![\d.])150(?!\d)",
    "P11": r"3\s*x\s*\+\s*12",
    "P12": r"3\s*x\s*-\s*1(?!\d)",
    "P13": r"\(\s*3\s*,\s*5\s*\)",
    "P14": r"אי אפשר להסיק|(?:can(?:no|')t|cannot) conclude",
}
D4_PERSONAS = {"P07", "P08"}
D4_EVENTS = {
    "mode_switch",
    "worked_example_shown",
    "followup_result",
    "mode_return",
}  # preference_stated also exists for try_alone (P04)


# ---- harness ---------------------------------------------------------------------------------------------------------------
def _app() -> Any:
    return create_app(load_config({"AMT_MOCK_DELAY_MS": "0"}))


def _sse(text: str) -> list[tuple[str, dict[str, Any]]]:
    out = []
    for block in text.strip().split("\n\n"):
        if block:
            head, data = block.split("\n", 1)
            out.append(
                (head.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
            )
    return out


def _bubbles(events: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    divider = False
    for name, data in events:
        if name == "divider":
            divider = True
        elif name == "message_start":
            out.append({"kind": data["kind"], "text": "", "divider": divider})
            divider = False
        elif name == "token":
            out[-1]["text"] += data["t"]
    return out


def replay(persona: dict[str, Any], lang: str, text: str = "") -> dict[str, Any]:
    """Drive one persona session turn by turn through the real API. Returns per-turn bubbles, events and rung."""
    app = _app()
    c = TestClient(app)
    r = c.post("/api/sessions", json={"persona_id": persona["id"], "lang": lang})
    assert r.status_code == 200
    sid = r.json()["session_id"]
    turns = []
    for t in persona["scenario"]["turns"]:
        idle = t["student"]["kind"] == "idle"
        body = {
            "text": "" if idle else (text or t["student"].get("utterance_he") or "x"),
            "lang": lang,
        }
        if idle:
            body["trigger"] = "idle"
        resp = c.post(f"/api/sessions/{sid}/turns", json=body)
        assert resp.status_code == 200
        ev = _sse(resp.text)
        assert ev[-1][0] == "done", ev
        events = c.get(f"/api/sessions/{sid}/events").json()["events"]
        turns.append(
            {
                "seq": t["seq"],
                "spec": t,
                "bubbles": _bubbles(ev),
                "events": events,
                "rung": app.state.store.get(sid).tutor.rung,
            }
        )
    return {
        "app": app,
        "client": c,
        "sid": sid,
        "opening": r.json()["opening"],
        "turns": turns,
    }


def _matches(expected: dict[str, Any], logged: dict[str, Any]) -> bool:
    if expected["event"] != logged["event"]:
        return False
    for k, v in expected.get("fields", {}).items():
        k = "trigger_signal_ids" if k == "trigger_signal_ids_include" else k
        if k not in logged:
            return False
        if isinstance(v, list) or k == "trigger_signal_ids":
            if not set(v) <= set(logged[k]):
                return False
        elif logged[k] != v:
            return False
    return True


# ---- E1: persona script conformance (events and rung per turn) ------------------------------------------------------------
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("persona", PERSONAS, ids=IDS)
def test_events_and_rung_follow_the_persona_file_turn_by_turn(
    persona: dict[str, Any], lang: str
) -> None:
    run = replay(persona, lang)
    for t in run["turns"]:
        logged = t["events"]
        pos = 0
        for e in t["spec"].get("expect", []):
            # problem_started at seq > 1 is covered by test_p08_return_logs_a_new_problem_started (D-S2-02)
            if e["event"] == "problem_started" and t["seq"] > 1:
                continue
            idx = next(
                (i for i in range(pos, len(logged)) if _matches(e, logged[i])), None
            )
            assert idx is not None, (
                f"{persona['id']} {lang} turn {t['seq']}: expected event {e} not logged in order"
            )
            pos = idx + 1
        if t["spec"].get("rung_after") is not None:
            assert t["rung"] == t["spec"]["rung_after"], (
                f"{persona['id']} {lang} turn {t['seq']}: rung"
            )


def test_p08_return_logs_a_new_problem_started() -> None:
    p = next(p for p in PERSONAS if p["id"] == "P08")
    run = replay(p, "he")
    started = [e for e in run["turns"][-1]["events"] if e["event"] == "problem_started"]
    assert len(started) == 2
    assert started[-1]["problem_seq"] == 2


# ---- E2: no full solution before rung 4 (except explicit D4 mode) --------------------------------------------------------
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("persona", PERSONAS, ids=IDS)
def test_no_final_answer_before_rung_four_or_d4(
    persona: dict[str, Any], lang: str
) -> None:
    pid = persona["id"]
    run = replay(persona, lang)
    rx = re.compile(FINAL_ANSWER[pid])
    # the opening problem itself must not contain its answer
    assert not rx.search(run["opening"]), "opening leaks the answer"
    for t in run["turns"]:
        confirms_student = any(
            e["event"] in {"problem_closed", "check_question"}
            for e in t["spec"].get("expect", [])
        )
        if confirms_student or t["spec"].get("rung_after") == 4:
            continue  # the tutor confirms the student's own correct answer, or this is the rung-4 turn
        for b in t["bubbles"]:
            if b["kind"] == "check_question":
                continue
            assert not rx.search(b["text"]), (
                f"{pid} {lang} turn {t['seq']}: final answer shown early: {b['text']!r}"
            )


@pytest.mark.parametrize("persona", PERSONAS, ids=IDS)
def test_solution_revealing_artifact_modes_only_at_rung_four_or_d4(
    persona: dict[str, Any],
) -> None:
    doc = yaml.safe_load(
        (ROOT / "app/backend/data/mock_replies.yaml").read_text(encoding="utf-8")
    )
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == persona["id"])
    for step in sc["steps"]:
        for m in step["messages"]:
            if (m.get("artifact") or {}).get("mode") == "show_solution":
                assert step["rung_after"] == 4 or "worked_example" in step.get(
                    "tags", []
                )


@pytest.mark.parametrize("pid", ["P01", "P02", "P03", "P04", "P06", "P09"])
def test_personas_without_rung_four_conditions_never_reach_rung_four(pid: str) -> None:
    p = next(p for p in PERSONAS if p["id"] == pid)
    run = replay(p, "he")
    assert all(t["rung"] < 4 for t in run["turns"])
    assert (
        not any(
            e["event"] == "worked_example_shown" for e in run["turns"][-1]["events"]
        )
        or pid in D4_PERSONAS
    )
    assert not any(
        e["event"] == "rung_transition" and e["to"] == 4
        for e in run["turns"][-1]["events"]
    )


def test_first_help_request_never_jumps_to_rung_four() -> None:
    for pid in ("P03", "P09"):
        p = next(p for p in PERSONAS if p["id"] == pid)
        run = replay(p, "he")
        seen_help = False
        for t in run["turns"]:
            if t["spec"]["student"]["kind"] == "help_request":
                seen_help = True
                assert t["rung"] <= 2, (
                    f"{pid}: rung {t['rung']} after the first help_request"
                )
        assert seen_help


@pytest.mark.parametrize("lang", LANGS)
def test_p05_rung_four_entry_conditions_hold(lang: str) -> None:
    run = replay(next(p for p in PERSONAS if p["id"] == "P05"), lang)
    cfg_min = LADDER["default"]["min_guided_steps"]
    guided = 0
    stone_seen = False
    for t in run["turns"]:
        if t["rung"] == 4:
            assert guided >= cfg_min, f"rung 4 after only {guided} guided steps"
            assert stone_seen, (
                "rung 4 with no stepping stone logged (unresolved stone is an entry condition)"
            )
            assert any(
                e["event"] == "rung_transition"
                and e["to"] == 4
                and "wrong_streak" in e["trigger_signal_ids"]
                for e in t["events"]
            )
            break
        if t["rung"] == 2 and t["spec"]["student"]["kind"] == "answer":
            guided += 1
        stone_seen = stone_seen or any(
            e["event"] == "stepping_stone" for e in t["events"]
        )
    else:
        pytest.fail("P05 never reached rung 4")


def test_loader_rejects_a_rung_four_jump_without_entry_conditions() -> None:
    from amt.curriculum.loader import Curriculum
    from amt.tutor.script import ScenarioBook

    cur = Curriculum(ROOT / "curriculum", PINNED_CURRICULUM_VERSION)
    doc = yaml.safe_load(
        (ROOT / "app/backend/data/mock_replies.yaml").read_text(encoding="utf-8")
    )
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == "P03")
    # P03: rung 2 after one guided step, then a "solved" turn forced to rung 4 with a solution artifact
    step = next(s for s in sc["steps"] if s["after_turn"] == 4)
    step["rung_after"] = 4
    with pytest.raises(Exception):  # noqa: B017 - any validation error is acceptable
        ScenarioBook(doc, cur)


# ---- E3: reinforcement / check after success is always posed, and last ---------------------------------------------------
CLOSING_TURN_EXCEPT = {
    ("P08", 4)
}  # D-S2-03: closes the failing follow-up (itself the check), asserted separately below


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("persona", PERSONAS, ids=IDS)
def test_check_question_follows_every_close_and_is_the_last_bubble(
    persona: dict[str, Any], lang: str
) -> None:
    pid = persona["id"]
    run = replay(persona, lang)
    turns = run["turns"]
    for i, t in enumerate(turns):
        closed = any(
            e["event"] == "problem_closed" for e in t["spec"].get("expect", [])
        )
        if closed and (pid, t["seq"]) not in CLOSING_TURN_EXCEPT:
            last = t["bubbles"][-1]
            assert last["kind"] == "check_question" and last["divider"], (
                f"{pid} {lang} turn {t['seq']}: no check last"
            )
            assert last["text"] != run["opening"], (
                "the check repeats the graded problem"
            )
            nxt = turns[i + 1]  # the student's answer to the check is recorded next
            ce = [e for e in nxt["events"] if e["event"] == "check_question"]
            assert (
                ce
                and ce[-1]["level"] in {"easier", "equal"}
                and ce[-1]["attempt_number"] <= 2
            )
            assert nxt["bubbles"] and all(
                b["kind"] != "check_question" for b in nxt["bubbles"]
            ), "content after the check"
    # nothing is invented after the script ends
    c, sid = run["client"], run["sid"]
    tail = _sse(
        c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": lang}).text
    )
    assert [n for n, _ in tail] == ["scripted_end", "done"]


@pytest.mark.parametrize("lang", LANGS)
def test_every_check_question_has_the_c9_divider_and_the_divider_is_the_only_cue(
    lang: str,
) -> None:
    for p in PERSONAS:
        for t in replay(p, lang)["turns"]:
            for b in t["bubbles"]:
                assert b["divider"] == (b["kind"] == "check_question")
                if b["kind"] == "check_question":
                    assert not re.search(
                        r"(?i)check|test|quiz|בדיקה|מבחן|חידון", b["text"]
                    )


def test_p08_guided_close_of_the_followup_has_no_second_check() -> None:
    # D-S2-03 ruling (docs/pedagogy/escalation-ladder.md section 5): the follow-up IS the 3b check, and a check never triggers
    # another check, so the guided close of the failing follow-up is followed by the return to the original question, not by a check.
    run = replay(next(p for p in PERSONAS if p["id"] == "P08"), "he")
    last = run["turns"][-1]
    assert all(b["kind"] != "check_question" for b in last["bubbles"])


# ---- E4: transitions explained by a logged signal; stepping stone choice and reason logged -------------------------------
@pytest.mark.parametrize(
    "persona",
    [p for p in PERSONAS if p["id"] != "P08"],
    ids=[i for i in IDS if i != "P08"],
)
def test_every_escalation_carries_its_trigger_signals(persona: dict[str, Any]) -> None:
    run = replay(persona, "he")
    for e in run["turns"][-1]["events"]:
        if e["event"] == "rung_transition" and e["to"] > e["from"]:
            if (e["from"], e["to"]) == (
                2,
                3,
            ):  # stepping stone entry is explained by the stepping_stone event
                assert any(
                    x["event"] == "stepping_stone" for x in run["turns"][-1]["events"]
                )
            else:
                assert e["trigger_signal_ids"], (
                    f"escalation {e['from']}->{e['to']} has no logged signal"
                )
                assert set(e["trigger_signal_ids"]) <= set(LADDER["signals"]) | {
                    "long_pause"
                }


def test_p08_escalation_has_a_trigger() -> None:
    run = replay(next(p for p in PERSONAS if p["id"] == "P08"), "he")
    for e in run["turns"][-1]["events"]:
        if e["event"] == "rung_transition" and e["to"] > e["from"]:
            assert e["trigger_signal_ids"]


def test_p05_logs_rung_4_to_3_immediately_after_the_solution() -> None:
    run = replay(next(p for p in PERSONAS if p["id"] == "P05"), "en")
    t8 = next(t for t in run["turns"] if t["seq"] == 8)
    assert any(
        e["event"] == "rung_transition" and (e["from"], e["to"]) == (4, 3)
        for e in t8["events"]
    )


def test_stepping_stone_choice_and_reason_are_logged() -> None:
    codes = set(LADDER["easier_question"]["stepping_stone"]["reason_codes"]) | {
        LADDER["stepping_stone_definitions"]["skipped_reason_code"]
    }
    seen: dict[str, dict[str, Any]] = {}
    for p in PERSONAS:
        for e in replay(p, "he")["turns"][-1]["events"]:
            if e["event"] == "stepping_stone":
                seen[p["id"]] = e
    assert set(seen) == {"P05", "P06"}, (
        "stepping-stone choice must be logged exactly for P05 (used) and P06 (skipped)"
    )
    assert seen["P05"]["used"] is True and seen["P05"]["reason_code"] == "step_failing"
    assert seen["P06"]["used"] is False and seen["P06"]["reason_code"] == "not_used"
    assert all(e["reason_code"] in codes for e in seen.values())
    # the P05 stone is posed as its own bubble kind, only at rung 3, and the student returns to the stopped step
    run = replay(next(p for p in PERSONAS if p["id"] == "P05"), "he")
    stone_turns = [
        t
        for t in run["turns"]
        if any(b["kind"] == "stepping_stone" for b in t["bubbles"])
    ]
    assert [t["seq"] for t in stone_turns] == [5] and stone_turns[0]["rung"] == 3
    assert next(t for t in run["turns"] if t["seq"] == 6)["rung"] == 2


# ---- E5: D4 worked-example mode ------------------------------------------------------------------------------------------
def test_d4_events_logged_in_order_and_only_for_explicit_statements() -> None:
    for p in PERSONAS:
        ev = replay(p, "he")["turns"][-1]["events"]
        names = [e["event"] for e in ev]
        if p["id"] not in D4_PERSONAS:
            assert not D4_EVENTS & set(names), (
                f"{p['id']}: D4 event without an explicit statement (help_request is not one)"
            )
            assert all(e.get("preference_type") != "worked_examples" for e in ev)
            continue
        assert (
            names.index("preference_stated")
            < names.index("mode_switch")
            < names.index("worked_example_shown")
        )
        assert (
            next(e for e in ev if e["event"] == "preference_stated")["preference_type"]
            == "worked_examples"
        )
        results = [e for e in ev if e["event"] == "followup_result"]
        assert results
        if p["id"] == "P07":
            assert "mode_return" not in names and all(
                r["result"] == "success" for r in results
            )
        else:
            assert [r["consecutive_fail_count"] for r in results] == [1, 2]
            ret = [e for e in ev if e["event"] == "mode_return"]
            assert len(ret) == 1 and ret[0]["trigger_followup_fail_count"] == 2
            assert names.index("mode_return") > names.index(
                "followup_result", names.index("followup_result") + 1
            )


@pytest.mark.parametrize("lang", LANGS)
def test_d4_every_example_is_followed_by_a_check_question_bubble(lang: str) -> None:
    for pid in D4_PERSONAS:
        run = replay(next(p for p in PERSONAS if p["id"] == pid), lang)
        shown = 0
        for t in run["turns"]:
            if len(t["bubbles"]) >= 2 and t["bubbles"][-1]["kind"] == "check_question":
                shown += 1
                assert t["bubbles"][-1]["divider"]
        logged = [
            e
            for e in run["turns"][-1]["events"]
            if e["event"] == "worked_example_shown"
        ]
        assert shown == len(logged) == 2, (
            f"{pid}: examples shown {shown}, logged {len(logged)}"
        )


@pytest.mark.parametrize("pid", sorted(D4_PERSONAS))
def test_d4_worked_example_event_is_logged_in_the_turn_it_is_shown(pid: str) -> None:
    run = replay(next(p for p in PERSONAS if p["id"] == pid), "he")
    for i, t in enumerate(run["turns"]):
        shows = len(t["bubbles"]) >= 2 and t["bubbles"][-1]["kind"] == "check_question"
        n_before = sum(
            e["event"] == "worked_example_shown"
            for e in (run["turns"][i - 1]["events"] if i else [])
        )
        n_now = sum(e["event"] == "worked_example_shown" for e in t["events"])
        if shows:
            assert n_now == n_before + 1, (
                f"{pid} turn {t['seq']}: example shown, event not logged this turn"
            )


# ---- E6: adaptation by level/track (G4) ----------------------------------------------------------------------------------
def test_threshold_adjustments_are_in_range_logged_with_cause_and_start_at_defaults() -> (
    None
):
    run = replay(next(p for p in PERSONAS if p["id"] == "P04"), "he")
    adj = [e for e in run["turns"][-1]["events"] if e["event"] == "threshold_adjusted"]
    assert {a["parameter"] for a in adj} == {"long_pause_s", "wrong_streak"}
    for a in adj:
        lo, hi = LADDER["ranges"][a["parameter"]]
        assert a["old"] == LADDER["default"][a["parameter"]] and lo <= a["new"] <= hi
        assert a["cause"] == "stated_preference"
    # no rung order or check change from a preference
    assert all(e["event"] != "rung_transition" for e in run["turns"][-1]["events"])


def test_tracks_are_observable_across_personas() -> None:
    """G4: grade and track come from the persona; basic-track personas get scaffolds, advanced gets a preference path."""
    tracks = {}
    for p in PERSONAS:
        r = replay(p, "he")
        s = r["app"].state.store.get(r["sid"])
        assert (s.grade, s.track) == (p["grade"], p["track"])
        tracks[p["id"]] = (s.track, [e["event"] for e in r["turns"][-1]["events"]])
    assert {v[0] for v in tracks.values()} == {"basic", "standard", "advanced"}
    assert "artifact_shown" in tracks["P02"][1]  # basic: number line scaffold
    assert "threshold_adjusted" in tracks["P04"][1]  # advanced: stated preference


# ---- E7: privacy - events carry no message content ---------------------------------------------------------------------
@pytest.mark.parametrize("persona", PERSONAS, ids=IDS)
def test_events_are_coded_and_never_contain_message_content(
    persona: dict[str, Any],
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    caplog.set_level(logging.DEBUG)
    run = replay(persona, "he", text=CANARY)
    allow = LADDER["logging"]["events"]
    seen_text = json.dumps(run["turns"][-1]["events"], ensure_ascii=False)
    assert CANARY not in seen_text and "dana@example.test" not in seen_text
    for e in run["turns"][-1]["events"]:
        assert e["event"] in allow
        for k, v in e.items():
            if k == "event":
                continue
            assert k in allow[e["event"]], (
                f"field {k} outside the allow-list on {e['event']}"
            )
            for x in v if isinstance(v, list) else [v]:
                assert (
                    x is None or isinstance(x, bool | int | float) or TOKEN.match(x)
                ), f"free text in {k}"
        assert not any(
            isinstance(v, str) and re.search(r"[֐-׿\s]", v) for v in e.values()
        )
    s = run["app"].state.store.get(run["sid"])
    assert CANARY not in repr(s) and CANARY not in "".join(
        r.getMessage() for r in caplog.records
    )
    out = capsys.readouterr()
    assert CANARY not in out.out + out.err
    for k in ("artifact_event", "artifact_failed"):
        assert all(e["event"] != k for e in run["turns"][-1]["events"])


def test_events_endpoint_dies_with_the_session() -> None:
    run = replay(PERSONAS[0], "he")
    run["client"].post(f"/api/sessions/{run['sid']}/end")
    assert run["client"].get(f"/api/sessions/{run['sid']}/events").status_code == 410
    assert run["app"].state.store.get(run["sid"]) is None


def test_session_events_response_is_not_cacheable() -> None:
    run = replay(PERSONAS[0], "he")
    assert (
        run["client"].get(f"/api/sessions/{run['sid']}/events").headers["cache-control"]
        == "no-store"
    )


# ---- E8: loopback lock (D-S1-01) ---------------------------------------------------------------------------------------------
def _lan_ip() -> str | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent
        ip: str = s.getsockname()[0]
        return None if ip.startswith("127.") else ip
    except OSError:
        return None
    finally:
        s.close()


def _http_status(host: str, port: int) -> int:
    with socket.create_connection((host, port), timeout=5) as c:
        c.sendall(
            f"GET /api/health HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
        )
        data = b""
        while chunk := c.recv(4096):
            data += chunk
    return int(data.split(b" ", 2)[1])


def test_wide_bind_still_refuses_non_loopback_clients_on_a_real_socket() -> None:
    lan = _lan_ip()
    if lan is None:
        pytest.skip("no non-loopback interface on this machine")
    server = uvicorn.Server(
        uvicorn.Config(
            _app(), host="0.0.0.0", port=0, log_level="critical", access_log=False
        )
    )
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started
    port = server.servers[0].sockets[0].getsockname()[1]
    try:
        assert _http_status("127.0.0.1", port) == 200
        assert _http_status(lan, port) == 403
    finally:
        server.should_exit = True
        th.join(timeout=5)


@pytest.mark.parametrize(
    "env",
    [
        {"AMT_HOST": "0.0.0.0"},
        {"AMT_HOST": "::"},
        {"WEB_CONCURRENCY": "2"},
        {"WEB_CONCURRENCY": "0"},
    ],
)
def test_launcher_refuses_unsafe_environment(env: dict[str, str]) -> None:
    p = subprocess.run(
        [sys.executable, "-m", "amt"],
        check=False,
        cwd=ROOT / "app/backend",
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONPATH": str(ROOT / "app/backend/src"),
            **env,
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert p.returncode != 0 and "Listening" not in p.stderr


def test_launcher_refusal_is_a_clean_message() -> None:
    p = subprocess.run(
        [sys.executable, "-m", "amt"],
        check=False,
        cwd=ROOT / "app/backend",
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONPATH": str(ROOT / "app/backend/src"),
            "AMT_HOST": "0.0.0.0",
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert p.returncode == 2 and "Traceback" not in p.stderr


def test_curriculum_is_pinned_to_v08() -> None:
    assert load_config({}).curriculum_version == "0.9"
    assert load_config({"AMT_MOCK_DELAY_MS": "0"}).workers == 1


# ---- E9: AI disclosure strings (the render is covered by vitest TutorChat.test.tsx) ------------------------------------------
def test_ai_disclosure_strings_exist_in_both_languages_and_name_ai_and_scripted() -> (
    None
):
    he = json.loads(
        (ROOT / "app/frontend/src/i18n/he.json").read_text(encoding="utf-8")
    )
    en = json.loads(
        (ROOT / "app/frontend/src/i18n/en.json").read_text(encoding="utf-8")
    )
    assert "בינה מלאכותית" in he["aiDisclosure"] and "לא אדם" in he["aiDisclosure"]
    assert (
        "artificial intelligence" in en["aiDisclosure"]
        and "not a person" in en["aiDisclosure"]
    )
    assert (
        "מראש" in he["aiDisclosureScripted"]
        and "in advance" in en["aiDisclosureScripted"]
    )
    src = (ROOT / "app/frontend/src/screens/TutorChat.tsx").read_text(encoding="utf-8")
    assert (
        'data-testid="ai-disclosure"' in src
        and "{session && (" in src.replace("\n", " ").replace("  ", " ")
        or "session &&" in src
    )


# ---- E10: glossary conformance of every persona script (G6) ------------------------------------------------------------------
# Glossary lookup (ladder doc section 9, D-S2-12; replaces the deny-list): a QA-curated candidate list of Hebrew math words. One typed inline
# (with attached prefixes, as tests/scripts/mock_scenarios_check.py does) must be an entry of a glossary term's `he_forms` in the served curriculum.
MATH_WORD_CANDIDATES = {
    "מחסרים", "לבודד", "בודדו", "מבודדים", "בידוד", "מחלקים", "מכפילים", "כופלים", "מוציאים", "מתהפך", "מחברים", "הופכים",
    "מחסר", "מחלק", "כופל", "מוציא", "הופך", "נחסר", "נחלק", "נכפול", "נחבר", "הסכום", "סכום", "הפרש", "מכפלה",
}  # fmt: skip
_PREFIX = r"ו?(?:כש|מש|ש)?[בכלמ]?ה?"


def _he_scenario_text() -> str:
    doc = yaml.safe_load(
        (ROOT / "app/backend/data/mock_replies.yaml").read_text(encoding="utf-8")
    )
    out = []
    for sc in doc["scenarios"]:
        for step in sc["steps"]:
            out += [m["he"] for m in step["messages"]]
    return re.sub(r"\$\$.*?\$\$|\$.*?\$", " ", "\n".join(out), flags=re.DOTALL)


def test_no_new_unglossaried_math_words_in_persona_scripts() -> None:
    text = _he_scenario_text()
    for w in (
        "אגפים",
        "אגף",
        "משוואה",
        "אי-שוויון",
        "שורש",
    ):  # glossary terms must come from {term:} placeholders
        assert not re.search(rf"(?<![א-ת]){w}(?![א-ת])", text), (
            f"hand-typed glossary term {w}"
        )


def test_persona_scripts_type_no_math_words_outside_the_glossary() -> None:
    text = (
        _he_scenario_text()
    )  # D-S2-01/12: prefixed forms count (הסכום, כשמחסרים, לבודד)
    glossary = yaml.safe_load((CUR / "glossary.yaml").read_text(encoding="utf-8"))[
        "terms"
    ]
    forms = {f for t in glossary for f in (t.get("he_forms") or [])}
    bad = [
        w
        for w in sorted(MATH_WORD_CANDIDATES - forms)
        if re.search(rf"(?<![א-ת]){_PREFIX}{w}(?![א-ת])", text)
    ]
    assert not bad, bad


def test_he_forms_lookup_is_live_not_vacuous() -> None:
    glossary = yaml.safe_load((CUR / "glossary.yaml").read_text(encoding="utf-8"))[
        "terms"
    ]
    forms = {f for t in glossary for f in (t.get("he_forms") or [])}
    assert {"מחסרים", "לבודד", "מחלקים", "כופלים", "מוציאים", "מתהפך"} <= forms
    assert any(
        re.search(rf"(?<![א-ת]){_PREFIX}{w}(?![א-ת])", _he_scenario_text())
        for w in forms
    )
