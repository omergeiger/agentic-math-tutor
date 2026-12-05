"""O13 demo autofill: the next scripted student reply for the presenter's read-only composer, the deliberate-mistake cue, and
the guarantee that it is read-only data (no cursor move, no event, no telemetry). Mock provider, synthetic personas only."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.tutor.autofill import is_mistake, reply_for

CFG = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
SCRIPTED = [p for p in CUR.personas if p not in ()]


def client(cfg: Config = CFG) -> TestClient:
    return TestClient(create_app(cfg))


def start(c: TestClient, persona: str | None, lang: str = "en") -> dict[str, Any]:
    body: dict[str, Any] = {"lang": lang}
    if persona:
        body["persona_id"] = persona
    return dict(c.post("/api/sessions", json=body).json())


def reply(c: TestClient, sid: str, lang: str = "en") -> dict[str, Any] | None:
    r = c.get(f"/api/sessions/{sid}/next-reply", params={"lang": lang})
    assert r.status_code == 200
    out: dict[str, Any] | None = r.json()["reply"]
    return out


def test_every_scripted_turn_has_text_in_both_languages() -> None:
    for pid in CUR.personas:
        for t in next(p for p in CUR._personas_doc if p["id"] == pid)["scenario"]["turns"]:  # noqa: SLF001
            if t["student"]["kind"] == "idle":
                continue
            for lang in ("he", "en"):
                got = reply_for(CUR, pid, int(t["seq"]), lang)
                assert got is not None and got["text"].strip(), (pid, t["seq"], lang)


def test_word_answers_have_hebrew_values() -> None:
    for p in CUR._personas_doc:  # noqa: SLF001
        for t in p["scenario"]["turns"]:
            v = t["student"].get("value")
            if isinstance(v, str) and re.search(r"[a-z]{3,}", v):
                he = reply_for(CUR, p["id"], int(t["seq"]), "he")
                assert he is not None and re.search(r"[֐-׿]", he["text"]), (p["id"], t["seq"])
                demo = t["student"]["demo_reply"]
                assert demo["verified"] is False


def test_math_only_answers_unchanged_in_hebrew() -> None:
    got = reply_for(CUR, "P05", 1, "he")
    assert got is not None and got["text"] == "x > -3"
    got = reply_for(CUR, "P05", 4, "he")
    assert got is not None and got["text"] == "נשאר אותו דבר"
    en = reply_for(CUR, "P05", 4, "en")
    assert en is not None and en["text"] == "stays the same"


def test_hebrew_wording_uses_glossary_terms() -> None:
    he = reply_for(CUR, "P14", 5, "he")
    assert he is not None and CUR.terms["sss"].he in he["text"]


def test_mistake_flag_on_scripted_mistakes_only() -> None:
    flags = {
        s: reply_for(CUR, "P05", s, "en")["mistake"] is not None  # type: ignore[index]
        for s in range(1, 10)
    }
    assert flags == {1: True, 2: True, 3: False, 4: True, 5: True, 6: True, 7: True, 8: True, 9: False}
    m = reply_for(CUR, "P05", 1, "en")["mistake"]  # type: ignore[index]
    assert m["name"] == CUR.misconceptions["MC-no-flip-on-negative-multiply"]["name_en"]
    he = reply_for(CUR, "P05", 1, "he")["mistake"]  # type: ignore[index]
    assert he["name"] == CUR.misconceptions["MC-no-flip-on-negative-multiply"]["name_he"]
    assert is_mistake({"student": {"kind": "answer", "value": "1", "note": "wrong again"}})
    assert not is_mistake({"student": {"kind": "answer", "value": "1"}, "expect": []})


def test_session_flag_and_walk_to_script_end() -> None:
    c = client()
    s = start(c, "P05")
    assert s["autofill"] is True
    sid, seen = s["session_id"], []
    while (r := reply(c, sid)) is not None:
        seen.append(r["text"])
        assert reply(c, sid) == r  # reading moves nothing
        c.post(f"/api/sessions/{sid}/turns", json={"text": r["text"], "lang": "en"})
    assert len(seen) == 9 and seen[0] == "x > -3" and seen[-1] == "x >= 4"


def test_idle_checkin_turn_is_skipped() -> None:
    c = client()
    s = start(c, "P03", "en")
    sid = s["session_id"]
    first = reply(c, sid)
    assert first is not None
    c.post(f"/api/sessions/{sid}/turns", json={"text": first["text"], "lang": "en"})
    nxt = reply(c, sid)
    assert nxt is not None and nxt["text"] != ""  # turn 3 (help request), not the idle turn 2


def test_no_autofill_in_free_practice_or_when_disabled() -> None:
    c = client()
    s = start(c, None)
    assert s["autofill"] is False
    assert c.get(f"/api/sessions/{s['session_id']}/next-reply").status_code == 404
    off = client(replace(CFG, demo_autofill=False))
    p = start(off, "P05")
    assert p["autofill"] is False
    assert off.get(f"/api/sessions/{p['session_id']}/next-reply").status_code == 404
    assert c.get("/api/sessions/nope/next-reply").status_code == 410


def test_next_reply_never_enters_events_or_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    c = client()
    s = start(c, "P05")
    sid = s["session_id"]
    before = c.get(f"/api/sessions/{sid}/events").json()
    calls: list[Any] = []
    import amt.telemetry as tel

    monkeypatch.setattr(tel.get_telemetry(), "model_call", lambda *a, **k: calls.append(a))
    r = c.get(f"/api/sessions/{sid}/next-reply", params={"lang": "en"})
    assert r.headers["cache-control"] == "no-store"
    assert calls == []
    after = c.get(f"/api/sessions/{sid}/events").json()
    assert before == after
    blob = repr(after)
    assert "x > -3" not in blob and "no flip" not in blob.lower()
    r1 = reply(c, sid)
    assert r1 is not None
    c.post(f"/api/sessions/{sid}/turns", json={"text": r1["text"], "lang": "en"})
    blob = repr(c.get(f"/api/sessions/{sid}/events").json())
    assert "x > -3" not in blob and "Not reversing" not in blob
