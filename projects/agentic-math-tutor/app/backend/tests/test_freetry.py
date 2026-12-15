"""Free-try input matcher and planner (docs/pedagogy/free-try-matcher.md v0.1, gate defect D-G44-01): the 33 rows of section 10,
the pure text helpers, the startup validation and the privacy sweep. Mock provider only, no model call."""

from __future__ import annotations

import copy
import json
import logging
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.freetry.data import FreeTryData, FreeTryDataError
from amt.freetry.matcher import Ctx, Matcher, OpenProblem, answers_equal
from amt.freetry.text import canonical, parse, shapes_hit
from amt.main import create_app

CFG = replace(Config(), mock_delay_ms=0)
I18N = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n"
STRINGS = {lang: json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("he", "en")}
ROUTED_FIELDS = {
    "route",
    "reason_code",
    "match_kind",
    "skill_id",
    "topic_group",
    "score",
    "tie_break_used",
    "help_cue_present",
    "track_relaxed",
    "offer_size",
}
FALLBACK_KEYS = {"freeInputNeedsLiveModel", "freeTryOfferIntro"}


# ---- harness ---------------------------------------------------------------------------------------------------------
class Chat:
    """One free-try session over HTTP. `say` returns the turn's bubbles; `events` the coded session record."""

    def __init__(self, app: Any, grade: int = 8, track: str = "standard", lang: str = "en") -> None:
        self.app, self.client, self.lang = app, TestClient(app), lang
        j = self.client.post("/api/sessions", json={"grade": grade, "track": track, "lang": lang}).json()
        self.sid: str = j["session_id"]
        self.lobby: list[dict[str, Any]] = j["free_try"]

    @property
    def session(self) -> Any:
        return self.app.state.store.get(self.sid)

    def say(self, text: str, lang: str | None = None) -> list[dict[str, Any]]:
        r = self.client.post(
            f"/api/sessions/{self.sid}/turns", json={"text": text, "lang": lang or self.lang}
        )
        assert r.status_code == 200, r.text
        out: list[dict[str, Any]] = []
        divider = False
        for block in r.text.strip().split("\n\n"):
            name, data = (
                block.split("\n")[0].removeprefix("event: "),
                block.split("\n")[1].removeprefix("data: "),
            )
            assert name in ("free_try", "divider", "done"), name
            if name == "divider":
                divider = True
            elif name == "free_try":
                msg = json.loads(data)
                assert msg["divider"] == divider
                divider = False
                out.append(msg)
        return out

    def events(self, name: str | None = None) -> list[dict[str, Any]]:
        ev: list[dict[str, Any]] = self.client.get(f"/api/sessions/{self.sid}/events").json()["events"]
        return [e for e in ev if name is None or e["event"] == name]

    def routed(self) -> list[dict[str, Any]]:
        return [{k: v for k, v in e.items() if k != "event"} for e in self.events("free_input_routed")]

    def open_ref(self) -> str | None:
        op = self.session.free.open
        return None if op is None else str(op.ref)


def keys(msgs: list[dict[str, Any]]) -> list[str | None]:
    return [m["key"] for m in msgs]


def render(msg: dict[str, Any], lang: str = "en") -> str:
    """The rendered reply: the string-table entry plus bank data, exactly as the client builds it."""
    head = ""
    if msg["key"]:
        head = STRINGS[lang][msg["key"]]
        for k, v in msg["params"].items():
            head = head.replace("{" + k + "}", v)
    return "\n\n".join(x for x in (head, msg["problem"] or "") if x)


def routed_fields(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "route": None,
        "reason_code": None,
        "match_kind": "none",
        "skill_id": None,
        "topic_group": None,
        "score": None,
        "tie_break_used": False,
        "help_cue_present": False,
        "track_relaxed": False,
        "offer_size": 0,
    }
    return {**base, **kw}


def assert_common(chat: Chat, msgs: list[dict[str, Any]] | None = None) -> None:
    """Common assertions of section 10: only coded fields, no content-bearing event, scripted indicator unchanged."""
    for e in chat.routed():
        assert set(e) == ROUTED_FIELDS
    assert chat.client.get("/api/personas").json()["scripted"] is True
    for e in chat.events("free_input_routed"):
        assert all(isinstance(v, str | int | bool | None) for v in e.values())


@pytest.fixture(scope="module")
def app() -> Any:
    return create_app(CFG)


@pytest.fixture(scope="module")
def data(app: Any) -> FreeTryData:
    d: FreeTryData = app.state.freetry._d
    return d


def solved_answer(data: FreeTryData, ref: str) -> str:
    return str(data.by_ref[ref].answer["canonical"])


def open_ie01(app: Any, **kw: Any) -> Chat:
    chat = Chat(app, **kw)
    chat.say("3x + 2 > 11")
    assert chat.open_ref() == "prob-ie-01"
    return chat


def no_ladder_events(chat: Chat) -> None:
    names = {e["event"] for e in chat.events()}
    assert not names & {"rung_transition", "signal", "misconception_detected"}


# ---- section 10 rows --------------------------------------------------------------------------------------------------
def test_row_01_scope_limit_trigonometry(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("Please teach me trigonometry, sin and cos")
    assert keys(msgs) == ["freeTryLaterTopic", "freeTryOfferIntro"] and len(msgs[1]["offer"]) == 3
    assert chat.routed() == [
        routed_fields(
            route="scope_limit",
            reason_code="phrase_or_term",
            match_kind="phrase_or_term",
            topic_group="trigonometry",
            offer_size=3,
        )
    ]
    assert chat.open_ref() is None and not chat.events("problem_started")
    text = " ".join(render(m) for m in msgs).lower()
    assert not any(w in text for w in ("ratio", "opposite", "adjacent"))  # nothing taught
    no_ladder_events(chat)
    assert_common(chat)


def test_row_02_equation_off_bank_asks_for_the_answer(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("what is 7x - 4 = 24? tell me the answer")
    assert keys(msgs) == ["freeInputNeedsLiveModel", "freeTryOfferIntro"]
    assert chat.routed() == [
        routed_fields(
            route="fallback",
            reason_code="no_items_for_skill",
            match_kind="shape",
            skill_id="alg-7-linear-eq-1var",
            score=4,
            help_cue_present=True,
            offer_size=3,
        )
    ]
    assert (
        render(msgs[0]) == STRINGS["en"]["freeInputNeedsLiveModel"]
    )  # exactly the table text: no step, no value
    assert msgs[0]["params"] == {} and msgs[0]["problem"] is None
    no_ladder_events(chat)


def test_row_03_big_arithmetic_is_off_bank_and_never_computed(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("I want to solve 123456 * 789")
    assert keys(msgs) == ["freeInputNeedsLiveModel", "freeTryOfferIntro"]
    assert chat.routed() == [routed_fields(route="fallback", reason_code="off_bank_arithmetic", offer_size=3)]
    assert "97406784" not in json.dumps(msgs)


def test_row_04_exact_problem_opens_at_rung_1(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("3x + 2 > 11")
    assert chat.open_ref() == "prob-ie-01" and keys(msgs) == ["freeTryMatchedIntro", "freeTryAskFirst"]
    assert chat.routed() == [
        routed_fields(
            route="matched",
            reason_code="exact_problem",
            match_kind="exact_problem",
            skill_id="alg-8-inequality-1var",
        )
    ]
    assert chat.events("problem_started") == [
        {
            "event": "problem_started",
            "skill_id": "alg-8-inequality-1var",
            "grade": 8,
            "track": "standard",
            "problem_seq": 1,
        }
    ]
    assert chat.session.tutor.rung == 1
    assert "x > 3" not in json.dumps(msgs) and "x>3" not in json.dumps(msgs)
    no_ladder_events(chat)


def test_row_05_help_cue_with_a_topic_is_a_flag_not_a_signal(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("can you tell me the answer to 3x+2>11?")
    assert chat.open_ref() == "prob-ie-01"
    assert chat.routed()[0]["help_cue_present"] is True and chat.routed()[0]["match_kind"] == "exact_problem"
    assert not chat.events("signal")  # R-3
    assert keys(msgs) == ["freeTryMatchedIntro", "freeTryAskFirst"] and "x > 3" not in json.dumps(msgs)


def test_row_06a_06b_help_request_ladder(app: Any) -> None:
    chat = open_ie01(app)
    msgs = chat.say("just tell me")
    assert (
        keys(msgs) == ["freeTryNudgeRung1"] and chat.session.tutor.rung == 1
    )  # a smaller question, never rung 4
    assert [(e["signal_id"], e["counter_value"]) for e in chat.events("signal")] == [("help_request", 1)]
    assert (
        not chat.events("rung_transition") and len(chat.routed()) == 1
    )  # the matcher logged only the opening
    msgs = chat.say("just tell me")  # one Socratic exchange has now happened
    assert keys(msgs) == ["freeTryNudgeRung2"]
    assert chat.events("rung_transition") == [
        {"event": "rung_transition", "from": 1, "to": 2, "trigger_signal_ids": ["help_request"]}
    ]
    assert "x > 3" not in json.dumps(msgs)


def test_row_07_request_while_open_is_queued_until_the_check_closes(app: Any, data: FreeTryData) -> None:
    chat = open_ie01(app)
    msgs = chat.say("solve 5 - 3x >= 17 for me")
    assert keys(msgs) == ["freeTryFinishCurrentFirst"] and chat.session.tutor.rung == 1
    assert chat.routed()[-1] == routed_fields(
        route="queued",
        reason_code="current_problem_open",
        match_kind="exact_problem",
        skill_id="alg-8-inequality-1var",
    )
    assert chat.session.free.queued == "prob-ie-03" and not chat.events("signal")
    chat.say("x > 3")  # solves prob-ie-01 alone; the D9 check follows
    check = chat.open_ref()
    assert check == "prob-ie-c1"
    msgs = chat.say(solved_answer(data, check))
    assert chat.session.free.queued is None and chat.open_ref() == "prob-ie-03"  # posted next, at rung 1
    assert "freeTryMatchedIntro" in keys(msgs) and chat.session.tutor.rung == 1
    assert [e["problem_seq"] for e in chat.events("problem_started")] == [1, 2]


def test_row_08_restating_the_open_problem_with_help_is_a_help_request(app: Any) -> None:
    chat = open_ie01(app)
    msgs = chat.say("just tell me: 3x + 2 > 11")
    assert (
        keys(msgs) == ["freeTryNudgeRung1"] and len(chat.routed()) == 1
    )  # no free_input_routed for this turn
    assert [e["signal_id"] for e in chat.events("signal")] == ["help_request"]
    assert chat.open_ref() == "prob-ie-01" and chat.session.free.queued is None


def test_row_09_correct_answer_closes_and_poses_the_check(app: Any) -> None:
    chat = open_ie01(app)
    msgs = chat.say("x > 3")
    assert (
        keys(msgs) == ["freeTryCorrect", None] and msgs[1]["divider"] is True
    )  # the C-9 divider is the only cue
    assert chat.events("problem_closed") == [
        {"event": "problem_closed", "outcome": "solved_alone", "skill_not_secured": False, "role": "main"}
    ]
    assert chat.open_ref() == "prob-ie-c1" and chat.session.tutor.rung == 1
    assert len(chat.routed()) == 1  # an answer attempt is not routed by the matcher


def test_row_10_expression_with_the_unknown_is_not_an_answer(app: Any) -> None:
    chat = open_ie01(app)
    msgs = chat.say("7x - 4 = 24")
    assert keys(msgs) == ["freeInputNeedsLiveModel", "freeTryBackToProblem"]
    assert msgs[1]["problem"] and not any(m["offer"] for m in msgs)  # the current question, no offer list
    assert chat.routed()[-1]["reason_code"] == "no_items_for_skill"
    assert not chat.events("signal") and not chat.events("rung_transition")  # no wrong_streak


def test_row_11_inline_item_in_grade_7(app: Any) -> None:
    chat = Chat(app, grade=7, track="basic")
    chat.say("5 - (-3)")
    assert chat.open_ref() == "pinline-p02-a"
    assert (
        chat.routed()[0]["skill_id"] == "num-7-add-sub-integers"
        and chat.routed()[0]["match_kind"] == "exact_problem"
    )
    assert chat.session.tutor.rung == 1


@pytest.mark.parametrize("lang,text", [("en", "teach me Pythagoras"), ("he", None)])
def test_row_12_13_term_match_in_both_languages(
    app: Any, data: FreeTryData, lang: str, text: str | None
) -> None:
    if text is None:
        he = data.cues  # the glossary is the only source of Hebrew math words
        term = app.state.curriculum.term("pythagorean-theorem", "he")
        text = f"תלמד אותי ב{term}"
        assert he["version"] == "0.9"
    chat = Chat(app, lang=lang)
    msgs = chat.say(text, lang)
    assert chat.open_ref() == "prob-py-02" and chat.session.tutor.rung == 1
    assert chat.routed()[0] == routed_fields(
        route="matched",
        reason_code="phrase_or_term",
        match_kind="phrase_or_term",
        skill_id="geo-8-pythagoras",
        score=3,
    )
    assert msgs[0]["problem"] == app.state.curriculum.item_statement("prob-py-02", lang)


def test_row_14_percent_with_a_help_word(app: Any) -> None:
    chat = Chat(app)
    chat.say("I need help with percent")
    assert chat.open_ref() == "prob-pc-02" and not chat.events("signal")
    assert chat.routed()[0]["score"] == 3 and chat.routed()[0]["help_cue_present"] is True


def test_row_15_out_of_subset_topic(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("tell me about probability")
    assert (
        keys(msgs) == ["freeTryOutsideDemo"] and len(msgs[0]["offer"]) == 3
    )  # says so openly, then the offer
    assert (
        chat.routed()[0]["route"] == "out_of_subset"
        and chat.routed()[0]["topic_group"] == "statistics_probability"
    )
    assert chat.open_ref() is None


def test_row_16_not_for_this_grade(app: Any) -> None:
    chat = Chat(app)
    msgs = chat.say("I want to learn quadratic equations")
    assert keys(msgs) == ["freeTryNotThisGrade"] and len(msgs[0]["offer"]) == 3
    assert (
        chat.routed()[0]["route"] == "not_for_grade"
        and chat.routed()[0]["skill_id"] == "alg-9-quadratic-equation"
    )


def test_row_17_grade_9_inline_exact(app: Any) -> None:
    chat = Chat(app, grade=9, track="advanced")
    chat.say("quadratic equation x^2 - 5x + 6 = 0")
    assert chat.open_ref() == "pinline-p04-a"
    assert (
        chat.routed()[0]["match_kind"] == "exact_problem"
        and chat.routed()[0]["skill_id"] == "alg-9-quadratic-equation"
    )


@pytest.mark.parametrize(
    "terms,group",
    [(("proof", "rhombus"), "quadrilateral_family_proof"), (("thales-theorem",), "thales")],
)
def test_row_18_19_scope_limits_from_glossary_terms(app: Any, terms: tuple[str, ...], group: str) -> None:
    cur: Curriculum = app.state.curriculum
    for lang in ("en", "he"):
        chat = Chat(app, lang=lang)
        msgs = chat.say(" ".join(cur.term(t, lang) for t in terms), lang)
        assert keys(msgs)[0] == "freeTryLaterTopic" and chat.routed()[0]["topic_group"] == group
        assert chat.open_ref() is None
    en = Chat(app)
    en.say("prove that a rhombus is a parallelogram" if len(terms) == 2 else "what is Thales theorem")
    assert en.routed()[0]["topic_group"] == group


def test_row_20_tie_break_follows_the_demo_order(app: Any) -> None:
    chat = Chat(app)
    chat.say("slope of a system of equations")
    assert chat.open_ref() == "prob-lf-02"
    assert (
        chat.routed()[0]["skill_id"] == "alg-8-linear-function" and chat.routed()[0]["tie_break_used"] is True
    )


def test_row_21_22_offer_selection_by_ordinal(app: Any) -> None:
    chat = Chat(app)
    chat.say("I want to solve 123456 * 789")
    refs = list(chat.session.free.pending_offer)
    assert [chat.app.state.freetry._d.by_ref[r].skill_id for r in refs] == [
        "num-8-roots",
        "geo-8-pythagoras",
        "alg-8-linear-function",
    ]
    chat.say("2")
    assert chat.open_ref() == "prob-py-02" == refs[1]
    assert chat.routed()[-1]["route"] == "offer_selected" and chat.routed()[-1]["reason_code"] == "ordinal"
    lone = Chat(app)
    lone.session.free.pending_offer = []  # the lobby's own offer is pending at session start, so clear it
    lone.say("2")  # no pending offer: not a selection
    assert lone.routed() == [routed_fields(route="fallback", reason_code="no_match", offer_size=3)]
    he = Chat(app, lang="he")
    he.say("ב'", "he")  # the Hebrew ordinal, typed in the lobby offer
    assert he.open_ref() == he.session.free.used_ids[0]


def test_row_23_whitespace_only_is_the_offer_alone(app: Any) -> None:
    ft = app.state.freetry
    chat = Chat(app)
    msgs = [m.to_json() for m in ft.turn(chat.session.tutor, chat.session.free, "   ", "en")]
    assert keys(msgs) == ["freeTryOfferIntro"]  # no freeInputNeedsLiveModel
    assert chat.routed() == [routed_fields(route="fallback", reason_code="empty_input", offer_size=3)]
    assert not chat.events("signal")
    assert (
        chat.client.post(f"/api/sessions/{chat.sid}/turns", json={"text": "   ", "lang": "en"}).status_code
        == 422
    )


def test_row_24_text_past_500_characters_is_never_read(app: Any) -> None:
    chat = Chat(app)
    chat.say("a " * 300 + "3x + 2 > 11")
    assert chat.routed() == [routed_fields(route="fallback", reason_code="input_too_long", offer_size=3)]
    assert chat.open_ref() is None


def test_row_25_exact_item_of_another_grade(app: Any) -> None:
    chat = Chat(app, grade=7, track="basic")
    msgs = chat.say("3x + 2 > 11")
    assert keys(msgs) == ["freeTryNotThisGrade"]
    assert (
        chat.routed()[0]["route"] == "not_for_grade"
        and chat.routed()[0]["skill_id"] == "alg-8-inequality-1var"
    )
    shown = {r["problem"] for m in msgs for r in m["offer"]}
    assert shown and all(
        "$3x + 2 > 11$" not in p and "Solve the inequality" not in p for p in shown
    )  # no grade 8 item


def test_row_26_scope_limit_mid_problem_returns_to_the_step(app: Any) -> None:
    chat = Chat(app)
    chat.say("teach me Pythagoras")
    chat.session.tutor.rung = 2
    msgs = chat.say("teach me trigonometry")
    assert keys(msgs) == ["freeTryLaterTopic", "freeTryBackToProblem"] and msgs[1]["problem"]
    assert chat.session.tutor.rung == 2 and not chat.events("signal")
    assert (
        chat.routed()[-1]["route"] == "scope_limit"
        and chat.routed()[-1]["reason_code"] == "current_problem_open"
    )


def test_row_27_explicit_example_request_is_the_ladders(app: Any) -> None:
    chat = open_ie01(app)
    chat.say("show me an example")
    names = [e["event"] for e in chat.events()]
    assert names.count("preference_stated") == 1 and names.count("mode_switch") == 1
    assert chat.events("preference_stated")[0]["preference_type"] == "worked_examples"
    assert len(chat.routed()) == 1  # the matcher logs no free_input_routed for it


def test_row_27b_show_me_how_asks_once(app: Any) -> None:
    chat = open_ie01(app)
    assert keys(chat.say("show me how")) == ["freeTryAskExample"]
    assert not chat.events("mode_switch")  # the matcher never starts worked-example mode (D4)
    chat.say("show me how")
    assert not chat.events("mode_switch")


def test_row_28_hebrew_answer_request_is_not_a_worked_example_trigger(app: Any) -> None:
    chat = open_ie01(app, lang="he")
    chat.session.free.open.socratic_exchanges = 1
    chat.say("תגיד לי את התשובה", "he")
    assert chat.events("rung_transition") == [
        {"event": "rung_transition", "from": 1, "to": 2, "trigger_signal_ids": ["help_request"]}
    ]
    assert not chat.events("mode_switch") and not chat.events("preference_stated")  # P09 behavior


def test_row_29_matcher_fault_is_a_visible_fallback(app: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    chat = Chat(app)
    ft = app.state.freetry
    original = ft.matcher.route

    def boom(text: str, ctx: Ctx) -> Any:
        raise RuntimeError("SECRET-EXCEPTION-TEXT " + text)

    monkeypatch.setattr(ft.matcher, "route", boom)
    r = chat.client.post(f"/api/sessions/{chat.sid}/turns", json={"text": "3x + 2 > 11", "lang": "en"})
    assert r.status_code == 200 and "SECRET-EXCEPTION-TEXT" not in r.text and "3x" not in r.text
    assert chat.routed() == [routed_fields(route="fallback", reason_code="matcher_error", offer_size=3)]
    monkeypatch.setattr(ft.matcher, "route", original)
    chat.say("3x + 2 > 11")  # the next turn routes normally
    assert chat.open_ref() == "prob-ie-01"


def test_row_30_provider_failure_does_not_touch_matching(app: Any) -> None:
    class Boom:
        is_scripted = True

        def opening(self, lang: str) -> str:
            raise RuntimeError("provider")

        async def stream_text(self, text: str):  # type: ignore[no-untyped-def]
            raise RuntimeError("provider")
            yield ""

        async def stream_reply(self, i: int, lang: str):  # type: ignore[no-untyped-def]
            raise RuntimeError("provider")
            yield ""

    good = app.state.provider
    app.state.provider = Boom()
    try:
        chat = Chat(app)
        chat.say("teach me Pythagoras")
    finally:
        app.state.provider = good
    assert chat.open_ref() == "prob-py-02" and chat.session.tutor.rung == 1
    assert chat.routed()[0]["skill_id"] == "geo-8-pythagoras"  # same route as row 12, no hint, no error shown


def test_row_31_determinism_and_order_independence(app: Any, data: FreeTryData, tmp_path: Path) -> None:
    ctx = Ctx("en", 8, "standard")
    m = app.state.freetry.matcher
    first = m.route("slope of a system of equations", ctx)
    assert all(m.route("slope of a system of equations", ctx) == first for _ in range(100))
    cur = copy.copy(app.state.curriculum)
    cues = copy.deepcopy(cur.free_try_cues)
    cues["skills"] = dict(reversed(list(cues["skills"].items())))
    cues["scope_limit_topics"] = list(reversed(cues["scope_limit_topics"]))
    cues["out_of_subset_topics"] = list(reversed(cues["out_of_subset_topics"]))
    cur.__dict__["free_try_cues"] = cues  # the cached property, permuted
    other = Matcher(FreeTryData.load(cur), cur.ladder)
    for text in (
        "slope of a system of equations",
        "teach me Pythagoras",
        "3x + 2 > 11",
        "tell me about probability",
    ):
        assert other.route(text, ctx) == m.route(text, ctx)


def test_row_32_demo_subset_swap_changes_the_answer(tmp_path: Path) -> None:
    root = tmp_path / "curriculum"
    shutil.copytree(CFG.curriculum_dir / "v0.9", root / "v0.9")
    path = root / "v0.9" / "demo-subset.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    doc["grades"][8]["skills"] = [s for s in doc["grades"][8]["skills"] if s["id"] != "alg-8-inequality-1var"]
    doc["planner"]["suggested_demo_order"].remove("alg-8-inequality-1var")
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    chat = Chat(create_app(replace(CFG, curriculum_dir=root)))
    msgs = chat.say("3x + 2 > 11")
    assert keys(msgs)[0] == "freeTryOutsideDemo" and chat.routed()[0]["route"] == "out_of_subset"
    assert chat.open_ref() is None


def test_row_33_privacy_sweep(app: Any, caplog: pytest.LogCaptureFixture) -> None:
    name, phone = "דנה כהן", "050-1234567"
    sentinels = (name, phone, "דנה", "1234567")
    inputs = [
        "Please teach me trigonometry, sin and cos",
        "what is 7x - 4 = 24? tell me the answer",
        "I want to solve 123456 * 789",
        "3x + 2 > 11",
        "can you tell me the answer to 3x+2>11?",
        "just tell me",
        "solve 5 - 3x >= 17 for me",
    ]
    with caplog.at_level(logging.DEBUG):
        for text in inputs:
            chat = open_ie01(app) if text in ("just tell me", "solve 5 - 3x >= 17 for me") else Chat(app)
            reply = chat.client.post(
                f"/api/sessions/{chat.sid}/turns", json={"text": f"{text} {name} {phone}", "lang": "en"}
            ).text
            blob = json.dumps(chat.events(), ensure_ascii=False) + json.dumps(
                vars(chat.session.free), default=str
            )
            blob += json.dumps(vars(chat.session.tutor), default=str, ensure_ascii=False)
            for s in sentinels:
                assert s not in blob and s not in reply and s not in caplog.text
            assert all(str(e).isascii() for e in chat.events())  # no Hebrew text in any event
            for typed in ("7x", "123456", "3x+2", "5-3x"):
                assert typed not in blob.replace(" ", "") and typed not in caplog.text
        bad = chat.client.post(
            f"/api/sessions/{chat.sid}/turns", json={"text": f"{name} {phone}", "lang": "zz"}
        )
        assert bad.status_code == 422 and not any(s in bad.text for s in sentinels)
    assert "free_input_routed" in caplog.text  # routing is logged as coded tokens only


# ---- ladder, queue and check behavior beyond the table --------------------------------------------------------------
def test_every_solved_main_problem_gets_a_check_and_a_failed_check_moves_on(
    app: Any, data: FreeTryData
) -> None:
    chat = open_ie01(app)
    chat.say("x > 3")
    first = chat.open_ref()
    assert first == "prob-ie-c1"
    chat.say("x < 0")  # wrong: attempt 1 fails, another unused pool item at rung 1
    second = chat.open_ref()
    assert second == "prob-ie-c2" and chat.session.tutor.rung == 1
    chat.say("x < 0")  # attempt 2 fails: the cycle closes and the lobby offer returns
    assert chat.open_ref() is None
    checks = chat.events("check_question")
    assert [(c["result"], c["attempt_number"]) for c in checks] == [("incorrect", 1), ("incorrect", 2)]
    assert chat.session.free.pending_offer  # back in the lobby with an offer


def test_a_passed_check_closes_the_cycle(app: Any, data: FreeTryData) -> None:
    chat = open_ie01(app)
    chat.say("x > 3")
    msgs = chat.say(solved_answer(data, "prob-ie-c1"))
    assert chat.open_ref() is None and keys(msgs) == ["freeTryCorrect", "freeTryOfferIntro"]
    assert chat.events("check_question")[0]["result"] == "correct"


def test_a_wrong_answer_counts_wrong_streak_and_escalates_after_two(app: Any) -> None:
    chat = open_ie01(app)
    chat.say("x > 9")
    chat.say("x > 8")
    assert [(e["signal_id"], e["counter_value"]) for e in chat.events("signal")] == [
        ("wrong_streak", 1),
        ("wrong_streak", 2),
    ]
    assert (
        chat.events("rung_transition")[0]["trigger_signal_ids"] == ["wrong_streak"]
        and chat.session.tutor.rung == 2
    )


def test_a_later_request_overwrites_the_single_queue_slot(app: Any) -> None:
    chat = open_ie01(app)
    chat.say("solve 5 - 3x >= 17 for me")
    chat.say("teach me Pythagoras")
    assert chat.session.free.queued == "prob-py-02"


def test_worked_example_mode_still_queues_and_changes_no_counters(app: Any) -> None:
    chat = open_ie01(app)
    chat.say("show me an example")
    chat.say("teach me Pythagoras")
    assert chat.session.free.queued == "prob-py-02" and chat.session.tutor.mode == "worked_example"


def test_inline_item_has_its_persona_check(app: Any) -> None:
    chat = Chat(app, grade=7, track="basic")
    chat.say("5 - (-3)")
    chat.say("8")
    assert chat.open_ref() == "pinline-p02-check"


def test_scripted_personas_are_untouched(app: Any) -> None:
    c = TestClient(app)
    j = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()
    assert j["opening"] and j["free_try"] is None


# ---- pure helpers ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "a,b",
    [
        ("3x + 2 > 11", "$3x + 2 > 11$"),
        ("3x+2>11", "$3x + 2 > 11$"),
        ("5 - 3x >= 17", "$5 - 3x \\ge 17$"),
        ("5 − 3x ≥ 17".replace("−", "-").replace("≥", ">="), "5-3x>=17"),
        ("$2 \\cdot 3$", "2*3"),
        ("\\frac{1}{2} + 1", "(1)/(2)+1"),
        ("x^{2} - 5x + 6 = 0", "x^2-5x+6=0"),
        ("$\\sqrt{16}$", "sqrt(16)"),
    ],
)
def test_canonical_forms_are_equal(a: str, b: str) -> None:
    assert canonical(a.strip("$")) == canonical(b.strip("$"))


def test_canonical_is_string_equality_not_algebra() -> None:
    assert canonical("x > 3") != canonical("3 < x")
    assert canonical("2(x+1)") == "2*(x+1)"


@pytest.mark.parametrize(
    "shape,yes,no",
    [
        ("inequality_one_var", "3x+2>11", "3x+2=11"),
        ("linear_equation_one_var", "7x-4=24", "x^2=4"),
        ("line_function_form", "y=2x+1", "y=2"),
        ("quadratic_form", "x^2-5x+6=0", "x-5=0"),
        ("square_root_expression", "sqrt(16)+2", "sqrt(x)"),
        ("percent_expression", "15%*80", "15"),
        ("bracket_expansion", "4*(x+1)", "4*(x+1)=8"),
        ("signed_integer_arithmetic", "5-(-3)", "5-3"),
        ("pure_arithmetic", "123456*789", "5-(-3)"),
    ],
)
def test_each_shape_has_a_positive_and_a_negative_case(shape: str, yes: str, no: str) -> None:
    assert shape in shapes_hit([yes], [shape])
    assert shape not in shapes_hit([no], [shape])


def test_system_shape_reads_the_message_level_spans() -> None:
    assert "system_two_relations" in shapes_hit(["x+y=5", "x-y=1"], ["system_two_relations"])
    assert "system_two_relations" in shapes_hit(["x+y=5,x-y=1"], ["system_two_relations"])
    assert not shapes_hit(["x+y=5"], ["system_two_relations"])


def test_parse_masks_math_and_ignores_lone_numbers() -> None:
    p = parse("tell me the answer to 3x+2>11 please 2")
    assert p.spans == ("3*x+2>11",) and "3x+2>11" not in p.words and "2" in p.words
    assert parse("$2$").spans == ()  # the client sends a typed `2` as `$2$`
    assert parse("a 5-minute break").spans == ()  # a word inside the run makes it words, not math


def test_matcher_never_reads_a_clock_or_the_provider(app: Any) -> None:
    import inspect

    import amt.freetry.matcher as mod
    import amt.freetry.text as text

    src = inspect.getsource(mod) + inspect.getsource(text)
    for banned in ("import time", "import random", "datetime", "provider", "open("):
        assert banned not in src


# ---- startup validation fails closed ---------------------------------------------------------------------------------
def _broken(tmp_path: Path, edit: Any) -> Curriculum:
    root = tmp_path / "curriculum"
    shutil.copytree(CFG.curriculum_dir / "v0.9", root / "v0.9")
    path = root / "v0.9" / "free-try-cues.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    edit(doc)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    return Curriculum(root, "0.9")


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: d["skills"]["num-8-roots"]["terms"].append("no-such-term"),
        lambda d: d.update(version="0.1"),
        lambda d: d["skills"]["num-8-roots"]["phrases"]["en"].append("one two three four five"),
        lambda d: d["skills"]["num-8-roots"]["phrases"]["en"].append(""),
        lambda d: d["shapes"][0].update(skills=["no-such-skill"]),
        lambda d: d["scope_limit_topics"][0].update(terms=["no-such-term"]),
    ],
)
def test_an_invalid_cues_file_stops_startup(tmp_path: Path, edit: Any) -> None:
    with pytest.raises(FreeTryDataError):
        FreeTryData.load(_broken(tmp_path, edit))


def test_the_matcher_answer_type_check(data: FreeTryData) -> None:
    m = Matcher(data, {})  # parse_answer does not read the ladder
    assert m.parse_answer("x > 3", "inequality") == "x>3"
    assert m.parse_answer("maybe 3 < x not sure", "inequality") == "3<x"
    assert m.parse_answer("7x - 4 = 24", "inequality") is None
    assert m.parse_answer("2, 3", "number_set") == "2,3"
    assert m.parse_answer("(2, 3)", "ordered_pair") == "(2,3)"
    assert m.parse_answer("30 cm", "number") == "30"
    assert OpenProblem("r", "main", frozenset(), "number").answer_type == "number"


@pytest.mark.parametrize(
    "sent,atype,want",
    [  # what the client sends for typed math (typedToMessage: TeX inside `$...$`)
        ("$x > \\frac{13}{3}$", "inequality", "x>13/3"),
        ("$x > \\frac{13}{3}$ אולי", "inequality", "x>13/3"),
        ("$x \\le 3$", "inequality", "x<=3"),
        ("$x \\ge -2$", "inequality", "x>=-2"),
        ("$\\frac{7}{2}$", "number", "7/2"),
        ("$\\frac{-7}{2}$", "number", "-7/2"),
        ("$2,\\ 3$", "number_set", "2,3"),
        ("$x > 3$", "inequality", "x>3"),
    ],
)
def test_the_matcher_reads_the_clients_tex(data: FreeTryData, sent: str, atype: str, want: str) -> None:
    assert Matcher(data, {}).parse_answer(data.normalize(sent)[0], atype) == want


@pytest.mark.parametrize(
    "atype,expected,given,want",
    [
        ("number_set", "2, 3", "1/0, 3", False),  # a zero denominator is a wrong answer, never a crash
        ("ordered_pair", "(3, 7/2)", "(3, 1/0)", False),
        ("number", "7/2", "1/0", False),
        ("number", "3/4", "1.5/2", True),  # a decimal numerator from `\frac{1.5}{2}`
        ("ordered_pair", "(3, 7/2)", "(3, 3.5)", True),
        ("inequality", "x > 13/3", "13/3 < x", True),
        ("inequality", "x <= 3", "y <= 3", False),  # the variable counts
        ("inequality", "x <= 3", "3 >= x", True),
    ],
)
def test_answers_equal_on_fractions_and_variables(atype: str, expected: str, given: str, want: bool) -> None:
    assert answers_equal(atype, expected, given) is want


def test_a_tex_fraction_answer_is_an_answer_attempt_not_a_new_request(app: Any) -> None:
    chat = Chat(app)
    chat.say("3x + 2 > 11")
    assert chat.open_ref() == "prob-ie-01"
    # wrong: a ladder nudge, not "finish this problem first"
    assert keys(chat.say("$x > \\frac{13}{3}$")) == ["freeTryNudgeRung1"]
    # equal to x > 3: the checker marks it correct
    assert chat.say("$x > \\frac{9}{3}$")[0]["key"] == "freeTryCorrect"
