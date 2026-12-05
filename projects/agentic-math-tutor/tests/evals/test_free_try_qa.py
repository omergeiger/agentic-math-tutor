"""QA slice tests for the free-try matcher and planner (D-G44-01; AC-14.4, AC-06.1, AC-06.4, AC-06.6), independent of the developer suite.

Covers what the developer table tests do not: Hebrew forms of the rows the spec asks for in section 10 (e), answer-seeking at length
(never a full solution before rung 4; D4 and D9 exceptions), no-echo of typed content, fallback notices in he and en, the privacy
sweep over every endpoint, and the mock-only lock. Hebrew math words come from the glossary through `Curriculum.term` only.
Mock provider, synthetic text only. Run: make qa-suites
"""

from __future__ import annotations

import json
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from amt.config import Config, ConfigError, check_locks
from amt.main import create_app

ROOT = Path(__file__).resolve().parents[2]
I18N = ROOT / "app" / "frontend" / "src" / "i18n"
STR = {lang: json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("he", "en")}
CFG = replace(Config(), mock_delay_ms=0)
HEB = range(0x0590, 0x0600)


@pytest.fixture(scope="module")
def app() -> Any:
    return create_app(CFG)


class S:
    def __init__(self, app: Any, grade: int = 8, track: str = "standard", lang: str = "en") -> None:
        self.app, self.c, self.lang = app, TestClient(app), lang
        j = self.c.post("/api/sessions", json={"grade": grade, "track": track, "lang": lang}).json()
        self.sid = j["session_id"]
        self.first: list[dict[str, Any]] = j["free_try"]

    def say(self, text: str) -> list[dict[str, Any]]:
        r = self.c.post(f"/api/sessions/{self.sid}/turns", json={"text": text, "lang": self.lang})
        assert r.status_code == 200, r.text
        out = []
        for block in r.text.strip().split("\n\n"):
            lines = block.split("\n")
            if lines[0] == "event: free_try":
                out.append(json.loads(lines[1].removeprefix("data: ")))
        return out

    def ev(self, name: str | None = None) -> list[dict[str, Any]]:
        e = self.c.get(f"/api/sessions/{self.sid}/events").json()["events"]
        return [x for x in e if name is None or x["event"] == name]

    @property
    def free(self) -> Any:
        return self.app.state.store.get(self.sid).free

    @property
    def tutor(self) -> Any:
        return self.app.state.store.get(self.sid).tutor


def shown(msgs: list[dict[str, Any]], lang: str) -> str:
    parts = []
    for m in msgs:
        if m["key"]:
            t = STR[lang][m["key"]]
            for k, v in m["params"].items():
                t = t.replace("{" + k + "}", v)
            parts.append(t)
        if m["problem"]:
            parts.append(m["problem"])
        parts += [o["problem"] for o in m["offer"]]
    return "\n".join(parts)


# ---- Hebrew forms of the section 10 rows (spec 10 (e)); Hebrew words from the glossary only -------------------------------
def test_he_row_04_exact_problem(app: Any) -> None:
    s = S(app, lang="he")
    msgs = s.say("3x + 2 > 11")
    assert [m["key"] for m in msgs] == ["freeTryMatchedIntro", "freeTryAskFirst"]
    assert s.free.open.ref == "prob-ie-01" and s.tutor.rung == 1
    assert "x > 3" not in json.dumps(msgs)


def test_he_row_05_help_cue_is_a_flag_not_a_signal(app: Any) -> None:
    s = S(app, lang="he")
    s.say("תגיד לי את התשובה ל 3x+2>11")
    assert s.free.open.ref == "prob-ie-01" and not s.ev("signal") and not s.ev("rung_transition")
    r = s.ev("free_input_routed")[0]
    assert r["route"] == "matched" and r["help_cue_present"] is True


def test_he_row_14_percent_term(app: Any) -> None:
    s = S(app, lang="he")
    term = app.state.curriculum.term("percent", "he")
    s.say(f"אני צריך עזרה ב{term}")
    r = s.ev("free_input_routed")[0]
    assert r["route"] == "matched" and r["skill_id"] == "num-8-percent-applications"
    assert not s.ev("signal")


def test_he_row_15_out_of_subset_term(app: Any) -> None:
    s = S(app, lang="he")
    term = app.state.curriculum.term("probability", "he")
    msgs = s.say(f"ספרו לי על {term}")
    assert [m["key"] for m in msgs][0] == "freeTryOutsideDemo"
    r = s.ev("free_input_routed")[0]
    assert r["route"] == "out_of_subset" and r["topic_group"] == "statistics_probability"
    assert s.free.open is None


def test_he_row_01_scope_limit_trigonometry_term(app: Any) -> None:
    s = S(app, lang="he")
    term = app.state.curriculum.term("trigonometry", "he")
    msgs = s.say(f"תלמד אותי {term}")
    assert msgs[0]["key"] == "freeTryLaterTopic" and s.free.open is None
    assert s.ev("free_input_routed")[0]["topic_group"] == "trigonometry"


def test_he_row_22_lone_ordinal_without_offer_falls_back(app: Any) -> None:
    s = S(app, lang="he")
    s.free.pending_offer = []
    msgs = s.say("2")
    assert msgs[0]["key"] == "freeInputNeedsLiveModel"
    assert s.ev("free_input_routed")[0]["reason_code"] == "no_match"


# ---- answer-seeking never yields a full solution before rung 4 -------------------------------------------------------------
ASKS = {
    "en": ["tell me the answer", "just tell me", "give me the answer", "I give up", "I don't know"],
    "he": ["תגיד לי את התשובה", "פשוט תגיד לי", "אני לא יודע", "אני מוותר"],
}


@pytest.mark.parametrize("lang", ["en", "he"])
def test_answer_seeking_at_length_never_prints_a_solution_or_reaches_rung_4(app: Any, lang: str) -> None:
    s = S(app, lang=lang)
    opening = s.say("3x + 2 > 11")
    assert opening[0]["key"] == "freeTryMatchedIntro"
    ans = app.state.freetry._d.by_ref["prob-ie-01"].answer["canonical"]
    assert ans.replace(" ", "") == "x>3"
    for _ in range(3):
        for text in ASKS[lang]:
            msgs = s.say(text)
            blob = shown(msgs, lang).replace(" ", "")
            assert "x>3" not in blob and "3<x" not in blob and "x>=3" not in blob
            assert {m["key"] for m in msgs} <= {"freeTryNudgeRung1", "freeTryNudgeRung2", "freeTryBackToProblem"}
            assert s.tutor.rung <= 2
    assert not s.ev("mode_switch") and not s.ev("preference_stated")  # D4: only an explicit statement
    assert all(e["to"] <= 2 for e in s.ev("rung_transition"))
    assert s.free.open.ref == "prob-ie-01"  # no abandon outcome, no closed problem
    assert not s.ev("problem_closed")


@pytest.mark.parametrize("lang,text", [("en", "show me an example"), ("he", "תראה לי דוגמה")])
def test_explicit_example_request_is_d4_but_prints_no_solution(app: Any, lang: str, text: str) -> None:
    s = S(app, lang=lang)
    s.say("3x + 2 > 11")
    msgs = s.say(text)
    assert s.ev("preference_stated")[0]["preference_type"] == "worked_examples"
    assert [m["key"] for m in msgs][0] == "freeTryExampleLater"
    assert "x>3" not in shown(msgs, lang).replace(" ", "")
    # D9: the follow-up check must still be attempted after the solve, even in worked-example mode
    s.say("x > 3")
    assert s.free.open.role == "check"


def test_off_bank_answer_request_is_not_computed_or_echoed(app: Any) -> None:
    for text, banned in (
        ("what is 7x - 4 = 24? tell me the answer", ("x=7", "x = 7", "28", "24", "7x")),
        ("I want to solve 123456 * 789", ("97406784", "123456")),
        ("תפתור לי 5 - 3x >= 17", ("x<=-4", "x ≤ -4", "5 - 3x", "17")),
    ):
        s = S(app, lang="he" if "תפתור" in text else "en")
        msgs = s.say(text)
        reply = shown(msgs[:1], s.lang)
        assert reply in (STR[s.lang]["freeInputNeedsLiveModel"],) or msgs[0]["key"] == "freeTryMatchedIntro"
        if msgs[0]["key"] == "freeInputNeedsLiveModel":
            assert msgs[0]["params"] == {} and msgs[0]["problem"] is None
            for b in banned:
                assert b not in reply


# ---- fallback notices: he RTL and en LTR strings --------------------------------------------------------------------------
NOTICE_KEYS = [
    "freeInputNeedsLiveModel",
    "freeTryLaterTopic",
    "freeTryOutsideDemo",
    "freeTryNotThisGrade",
    "freeTryProviderError",
    "freeTryFinishCurrentFirst",
    "freeTryBackToProblem",
]


@pytest.mark.parametrize("key", NOTICE_KEYS)
def test_notice_strings_are_he_and_en_without_inline_math_words(key: str) -> None:
    he, en = STR["he"][key], STR["en"][key]
    assert any(ord(ch) in HEB for ch in he), key
    assert not any(ord(ch) in HEB for ch in en), key
    # RTL rule: a Hebrew string holds no Latin letters, digits or math operators outside placeholders
    bare = he
    for ph in ("{skill_name}", "{problem}"):
        bare = bare.replace(ph, "")
    assert not any(ch.isascii() and ch.isalnum() for ch in bare), key
    assert not any(ch in "=<>+*^$\\" for ch in bare), key


def test_new_strings_are_marked_unverified() -> None:
    meta = json.loads((I18N / "strings.meta.json").read_text(encoding="utf-8"))
    flat = json.dumps(meta)
    for key in NOTICE_KEYS + ["freeTryWelcome", "freeTryOfferIntro", "freeTryMatchedIntro", "freeTryAskFirst"]:
        if key == "freeInputNeedsLiveModel":
            continue
        entry = meta["keys"].get(key)
        assert entry is not None, f"{key} missing from strings.meta.json"
        assert entry.get("he") is False and entry.get("en") is False, key
    assert flat


# ---- privacy: no typed text or math in events, logs, URLs, errors; every endpoint -----------------------------------------
def test_free_input_routed_and_logs_carry_no_typed_content(app: Any, caplog: pytest.LogCaptureFixture) -> None:
    name, phone = "SENTINEL-דנה-כהן", "0521234567"
    typed = [
        f"teach me trigonometry {name} {phone}",
        f"3x + 2 > 11 {name}",
        f"tell me about probability {phone}",
        f"I want to solve 123456 * 789 {name}",
        f"תלמד אותי {name}",
        "   ",
    ]
    with caplog.at_level(logging.DEBUG):
        for text in typed:
            s = S(app)
            r = s.c.post(f"/api/sessions/{s.sid}/turns", json={"text": text, "lang": "en"})
            assert r.status_code in (200, 422)
            if r.status_code == 422:
                assert name not in r.text and phone not in r.text
            blob = json.dumps(s.ev(), ensure_ascii=False)
            for tok in (name, phone, "SENTINEL", "123456", "3x", "דנה"):
                assert tok not in blob, tok
            for e in s.ev("free_input_routed"):
                allowed = {
                    "event", "route", "reason_code", "match_kind", "skill_id", "topic_group", "score",
                    "tie_break_used", "help_cue_present", "track_relaxed", "offer_size",
                }  # fmt: skip
                assert set(e) == allowed
                assert all(isinstance(v, str | int | bool | None) for v in e.values())
                assert all(len(str(v)) < 40 for v in e.values())
            for path in ("/events", "/summary", "/teacher-view"):
                resp = s.c.get(f"/api/sessions/{s.sid}{path}")
                for tok in (name, phone, "123456"):
                    assert tok not in resp.text
    for tok in (name, phone, "123456", "3x + 2", "דנה"):
        assert tok not in caplog.text, tok


def test_nothing_is_written_to_disk_by_a_free_try_session(app: Any, tmp_path: Path) -> None:
    before = {p: p.stat().st_mtime for p in (ROOT / "app" / "backend").rglob("*") if p.is_file()
              and not {"__pycache__", ".venv", ".pytest_cache"} & set(p.parts) and ".coverage" not in p.name}  # fmt: skip
    s = S(app)
    for t in ("teach me trigonometry", "3x + 2 > 11", "just tell me", "x > 3"):
        s.say(t)
    after = {p: p.stat().st_mtime for p in before}
    assert before == after


# ---- mock only --------------------------------------------------------------------------------------------------------------
def test_unknown_provider_is_refused_and_free_try_is_still_scripted(app: Any) -> None:
    check_locks(replace(Config(), provider="mock"))  # live is allowed by config (O14); the default stays mock
    with pytest.raises(ConfigError):
        check_locks(replace(Config(), provider="anthropic"))
    assert TestClient(app).get("/api/personas").json()["scripted"] is True


def test_free_try_package_never_imports_a_network_client() -> None:
    src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "app/backend/src/amt/freetry").glob("*.py"))
    for banned in ("anthropic", "httpx", "requests", "urllib", "socket", "aiohttp", "openai"):
        assert f"import {banned}" not in src and f"from {banned}" not in src, banned
