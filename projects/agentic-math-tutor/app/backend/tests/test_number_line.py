"""number-line, server side (slice 12): params validation, the 8-way grading table, mc_id rule, leak and privacy properties,
neutral feedback strings, SSE wiring and the answer endpoint. Mock provider only, no network, synthetic personas only."""

from __future__ import annotations

import itertools
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from amt.artifacts import number_line as nl
from amt.artifacts.registry import ArtifactError, manifest, schema
from amt.config import Config
from amt.curriculum.loader import Curriculum
from amt.main import create_app
from amt.session.store import Session

BASE = replace(Config(), mock_delay_ms=0)
CUR = Curriculum(BASE.curriculum_dir, BASE.curriculum_version)
ALLOW = CUR.event_allow_list
FE = BASE.frontend_dist.parent / "src" / "i18n"
MC = "MC-no-flip-on-negative-multiply"
IE = {i: CUR.item(i) for i in ("prob-ie-01", "prob-ie-02", "prob-ie-03", "prob-ie-04")}


def make(item_id: str = "prob-ie-02", rung: int = 1, **kw: Any) -> nl.NumberLineArtifact:
    return nl.build(CUR.item(item_id), "en", rung, mode=kw.pop("mode", "mark_solution"), **kw)


# -- params and the registry ----------------------------------------------------------------------------------------------


def test_manifest_and_schema_exist_for_number_line() -> None:
    assert "number-line" in manifest() and schema("number-line")["$id"] == "number-line"


def test_every_number_line_mark_solution_item_in_the_bank_validates_and_agrees_with_its_operator() -> None:
    n = 0
    for item in CUR._bank.values():
        art = item.get("artifact") or {}
        if art.get("template") != "number-line" or art["params"]["mode"] != "mark_solution":
            continue
        n += 1
        params = nl.resolve_params(item)
        sol = nl.parse_inequality(params["solution"])
        assert params["closed"] == sol.closed
        if "basic" in item["tracks"]:  # basic track: step 1 and at most 13 ticks
            lo, hi = params["range"]
            assert params.get("step", 1) == 1 and hi - lo + 1 <= 13
        # the stated answer of the item is the same inequality the template grades against
        assert nl.parse_inequality(item["answer"]["canonical"]) == sol
    assert n >= 6  # prob-ie-01..04 and the two free-response checks


@pytest.mark.parametrize(
    "bad",
    [
        {"solution": "x < -3", "closed": True},  # closed disagrees with the operator
        {"solution": "x <= -3", "closed": False},
        {"solution": "x < -5", "range": [-6, 6]},  # boundary has less than 2 ticks of margin
        {"solution": "x < 5", "range": [-6, 6]},
        {"range": [6, -6]},  # reversed
        {"solution": "x ~ 3"},  # not an inequality
        {"step": 3},  # not an allowed step
        {"range": [-500, 6]},  # outside the schema bounds
    ],
)
def test_bad_params_are_refused_with_params_invalid(bad: dict[str, Any]) -> None:
    item = {
        "artifact": {"template": "number-line", "params": {**IE["prob-ie-02"]["artifact"]["params"], **bad}}
    }
    with pytest.raises(ArtifactError) as e:
        nl.resolve_params(item)
    assert e.value.reason_code == "params_invalid"


def test_wrong_template_is_refused() -> None:
    with pytest.raises(ArtifactError) as e:
        nl.resolve_params({"artifact": {"template": "quick-quiz"}})
    assert e.value.reason_code == "template_not_allowed"


def test_unbuilt_modes_are_refused_by_build() -> None:
    with pytest.raises(ArtifactError):
        nl.build(CUR.item("prob-ie-s2"), "en", 1)  # compare_points


# -- grading table (spec test 8) ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("item_id", ["prob-ie-02", "prob-ie-03"])
def test_grading_table_all_eight_combinations(item_id: str) -> None:
    item = CUR.item(item_id)
    sol = nl.parse_inequality(item["artifact"]["params"]["solution"])
    errors = {nl.parse_inequality(e["wrong_answer"]).triple for e in item["common_errors"]}
    other = {"larger": "smaller", "smaller": "larger"}
    for b_ok, c_ok, d_ok in itertools.product((True, False), repeat=3):
        art = make(item_id)
        boundary = sol.boundary if b_ok else sol.boundary + 1
        closed = sol.closed if c_ok else not sol.closed
        direction = sol.direction if d_ok else other[sol.direction]
        result, event = art.submit(ALLOW, boundary=boundary, closed=closed, direction=direction)
        expected = "correct" if (b_ok and c_ok and d_ok) else ("partial" if b_ok else "incorrect")
        assert result == expected, (b_ok, c_ok, d_ok)
        want_mc = MC if (boundary, closed, direction) in errors else None
        assert event["mc_id"] == want_mc, (b_ok, c_ok, d_ok)
        assert event["result"] == result and event["attempt_n"] == 1 and event["kind"] == "answer_submitted"


def test_spec_examples_for_x_greater_than_3() -> None:
    def res(b: float, closed: bool, d: str) -> tuple[str, str | None]:
        r, e = make("prob-ie-01").submit(ALLOW, boundary=b, closed=closed, direction=d)
        return r, e["mc_id"]

    assert res(3, False, "larger") == ("correct", None)
    assert res(3, False, "smaller") == ("partial", None)  # no common_errors on this item: mc_id null
    assert res(3, True, "larger") == ("partial", None)
    assert res(3, True, "smaller") == ("partial", None)
    assert res(2, False, "larger") == ("incorrect", None)


def test_prob_ie_02_typed_x_greater_than_minus_3_is_partial_with_the_catalog_misconception() -> None:
    r, e = make("prob-ie-02").submit(ALLOW, boundary=-3, closed=False, direction="larger")
    assert (r, e["mc_id"]) == ("partial", MC)
    r, e = make("prob-ie-03").submit(ALLOW, boundary=-4, closed=True, direction="larger")
    assert (r, e["mc_id"]) == ("partial", MC)


def test_open_closed_error_has_no_misconception() -> None:
    r, e = make("prob-ie-02").submit(ALLOW, boundary=-3, closed=True, direction="smaller")
    assert (r, e["mc_id"]) == ("partial", None)


def test_correct_locks_and_attempts_count_per_artifact() -> None:
    art = make()
    assert art.submit(ALLOW, boundary=0, closed=False, direction="smaller")[1]["attempt_n"] == 1
    assert art.submit(ALLOW, boundary=-3, closed=False, direction="larger")[1]["attempt_n"] == 2
    assert art.submit(ALLOW, boundary=-3, closed=False, direction="smaller")[0] == "correct"
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, boundary=-3, closed=False, direction="smaller")


def test_decimal_boundary_tolerance() -> None:
    item = {
        "artifact": {
            "template": "number-line",
            "params": {
                "range": [-5, 5],
                "solution": "x > 1.5",
                "closed": False,
                "mode": "mark_solution",
                "step": 0.5,
            },
        }
    }
    art = nl.build(item, "en", 1)
    assert art.submit(ALLOW, boundary=1.5 + 1e-12, closed=False, direction="larger")[0] == "correct"
    assert make().submit(ALLOW, boundary=-3.0000001, closed=False, direction="smaller")[0] == "incorrect"


@pytest.mark.parametrize(
    "bad",
    [
        {"boundary": None},
        {"boundary": float("nan")},
        {"boundary": float("inf")},
        {"boundary": 99},  # outside the range
        {"boundary": True},
        {"closed": None},
        {"closed": 1},
        {"direction": "left"},
        {"direction": None},
    ],
)
def test_malformed_answers_are_refused(bad: dict[str, Any]) -> None:
    good: dict[str, Any] = {"boundary": -3, "closed": False, "direction": "smaller"}
    with pytest.raises(ArtifactError):
        make().submit(ALLOW, **{**good, **bad})


# -- leak and privacy properties (spec tests 5, 9, 10) --------------------------------------------------------------------


def test_mark_solution_render_has_no_solution_closed_or_mc() -> None:
    art = make()
    payload = art.render()
    assert set(payload) == {
        "artifact_id",
        "template_id",
        "schema_version",
        "mode",
        "range",
        "step",
        "variable",
    }
    blob = json.dumps(
        {k: v for k, v in payload.items() if k != "mode"}
    )  # the mode name itself says "solution"
    for leak in ("solution", "closed", "mc_id", "MC-", "x < -3", "shown", "canonical"):
        assert leak not in blob
    assert payload["range"] == [-6, 6] and payload["step"] == 1 and payload["variable"] == "x"
    assert "boundary" not in repr(art) and "MC-" not in repr(art) and "Inequality" not in repr(art)


def test_show_solution_is_refused_at_rungs_1_to_3_and_draws_the_ray_at_rung_4() -> None:
    for rung in (1, 2, 3):
        with pytest.raises(ArtifactError) as e:
            make(rung=rung, mode="show_solution")
        assert e.value.reason_code == "mode_not_allowed_at_rung"
    shown = make(rung=4, mode="show_solution").render()
    assert shown["shown"] == {"boundary": -3, "closed": False, "direction": "smaller"}
    assert "method" not in json.dumps(shown)


def test_worked_example_permits_show_solution_at_rung_1() -> None:
    assert make(rung=1, mode="show_solution", worked_example=True).mode == "show_solution"


def test_stored_events_never_carry_values_and_partial_needs_a_right_boundary() -> None:
    art_boundaries = (-5, -3, 0)
    seen = []
    for b, c, d in itertools.product(art_boundaries, (True, False), ("smaller", "larger")):
        art = make()
        _, e = art.submit(ALLOW, boundary=b, closed=c, direction=d)
        seen.append((b, e))
        assert set(e) <= ALLOW["artifact_event"] | {"event"}
        assert not {"boundary", "closed", "direction", "answer", "value"} & set(e)
        if e["result"] == "partial":
            assert b == -3
        assert str(b) not in json.dumps({k: v for k, v in e.items() if k != "attempt_n"}) or b == 0
    assert len(seen) == 12


def test_reset_event_has_no_result_and_counts_no_attempt() -> None:
    art = make()
    e = art.reset(ALLOW)
    assert (e["kind"], e["result"], e["attempt_n"], e["mc_id"]) == ("reset", "none", 0, None)
    assert art.attempts == 0


# -- strings (spec tests 10 and 12) ---------------------------------------------------------------------------------------

NL_KEYS = [
    "nl.title", "nl.openToggle", "nl.closedToggle", "nl.dirSmaller", "nl.dirLarger", "nl.rayLabel", "nl.check",
    "nl.reset", "nl.handleValueText", "nl.feedbackCorrect", "nl.feedbackPartial", "nl.feedbackIncorrect",
    "nl.failedToRender",
]  # fmt: skip


def _tables() -> tuple[dict[str, str], dict[str, str], dict[str, Any]]:
    he = json.loads((FE / "he.json").read_text(encoding="utf-8"))
    en = json.loads((FE / "en.json").read_text(encoding="utf-8"))
    meta = json.loads((FE / "strings.meta.json").read_text(encoding="utf-8"))["keys"]
    return he, en, meta


def test_all_nl_keys_exist_unverified_and_terms_resolve_in_the_glossary() -> None:
    he, en, meta = _tables()
    import re

    for k in NL_KEYS + ["outcomeUnresolved", "resultPartial", "resultNotFinished"]:
        assert k in he and k in en, k
        assert meta[k]["he"] is False and meta[k]["en"] is False, k
        for table in (he, en):
            for term_id in re.findall(r"\{term:([a-z0-9-]+)\}", table[k]):
                assert CUR.term(term_id, "he") and CUR.term(term_id, "en"), (k, term_id)
    for tid in ("open-circle", "closed-circle", "ray", "number-line"):
        assert tid in CUR.terms


def test_feedback_never_names_the_direction_the_sign_or_the_flip() -> None:
    he, en, _ = _tables()
    for k in ("nl.feedbackCorrect", "nl.feedbackPartial", "nl.feedbackIncorrect", "nl.failedToRender"):
        for text in (he[k], en[k]):
            low = text.lower()
            for banned in ("flip", "revers", "sign", "larger", "smaller", "greater", "<", ">", "left", "!"):
                assert banned not in low, (k, banned)
            assert not any(ch.isdigit() for ch in text)
    for k in ("nl.dirSmaller", "nl.dirLarger"):  # the logical words, never left or right (Hebrew rule)
        assert "שמאל" not in he[k] and "ימין" not in he[k]


def test_teacher_name_follows_the_glossary_term() -> None:
    names = yaml.safe_load((BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"))["templates"]
    assert names["number-line"]["he"] == CUR.term("number-line", "he")
    assert names["number-line"]["en"].lower() == CUR.term("number-line", "en").lower()


# -- API wiring ---------------------------------------------------------------------------------------------------------------


def _sse(text: str) -> list[tuple[str, Any]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n")
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def _session(c: TestClient, sid: str) -> Session:
    s: Session | None = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert s is not None
    return s


@pytest.fixture
def p05() -> tuple[TestClient, str, dict[str, Any]]:
    c = TestClient(create_app(BASE))
    sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    r = c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"})
    parts = _sse(r.text)
    return c, sid, next(d for n, d in parts if n == "artifact")


def _post(c: TestClient, sid: str, aid: str, **body: Any) -> Any:
    return c.post(
        f"/api/sessions/{sid}/artifacts/{aid}/answer",
        json={"kind": body.pop("kind", "answer_submitted"), **body},
    )


def test_p05_turn_1_streams_the_number_line_after_its_text_and_leaks_nothing(
    p05: tuple[TestClient, str, dict[str, Any]],
) -> None:
    c, sid, payload = p05
    assert payload["template_id"] == "number-line" and payload["mode"] == "mark_solution"
    blob = json.dumps({k: v for k, v in payload.items() if k != "mode"})
    for leak in ("solution", "closed", "MC-", "-3"):
        assert leak not in blob


def test_partial_answer_records_event_with_mc_and_does_not_leak_it_to_the_client(
    p05: tuple[TestClient, str, dict[str, Any]],
) -> None:
    c, sid, payload = p05
    r = _post(c, sid, payload["artifact_id"], boundary=-3, closed=False, direction="larger")
    assert r.status_code == 200 and r.json() == {"result": "partial"}
    assert "MC-" not in r.text and r.headers["cache-control"] == "no-store"
    ev = [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"]
    assert [(e["kind"], e["result"], e["mc_id"]) for e in ev] == [("answer_submitted", "partial", MC)]
    rows = c.get(f"/api/sessions/{sid}/events").json()["teacher_rows"]
    assert rows == [{"row": "artifact_interaction", "template": "Number line", "result_label": "partial"}]


def test_incorrect_then_correct_and_reset(p05: tuple[TestClient, str, dict[str, Any]]) -> None:
    c, sid, payload = p05
    aid = payload["artifact_id"]
    assert _post(c, sid, aid, boundary=2, closed=False, direction="smaller").json() == {"result": "incorrect"}
    assert _post(c, sid, aid, kind="reset").json() == {"result": "reset"}
    assert _post(c, sid, aid, boundary=-3, closed=False, direction="smaller").json() == {"result": "correct"}
    kinds = [
        (e["kind"], e["result"]) for e in _session(c, sid).tutor.events if e["event"] == "artifact_event"
    ]
    assert kinds == [("answer_submitted", "incorrect"), ("reset", "none"), ("answer_submitted", "correct")]
    labels = [r["result_label"] for r in c.get(f"/api/sessions/{sid}/events").json()["teacher_rows"]]
    assert labels == ["wrong", "reset", "correct"]


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "answer_submitted"},
        {"kind": "answer_submitted", "boundary": "3", "closed": False, "direction": "larger"},
        {"kind": "answer_submitted", "boundary": True, "closed": False, "direction": "larger"},
        {"kind": "answer_submitted", "boundary": 1000, "closed": False, "direction": "larger"},
        {"kind": "answer_submitted", "boundary": 1, "closed": "yes", "direction": "larger"},
        {"kind": "answer_submitted", "boundary": 1, "closed": False, "direction": "up"},
        {"kind": "answer_submitted", "boundary": 1, "closed": False, "direction": "larger", "extra": 1},
    ],
)
def test_malformed_bodies_are_422_without_echo(
    p05: tuple[TestClient, str, dict[str, Any]], body: dict[str, Any]
) -> None:
    c, sid, payload = p05
    r = c.post(f"/api/sessions/{sid}/artifacts/{payload['artifact_id']}/answer", json=body)
    assert r.status_code == 422 and "1000" not in r.text


def test_quiz_artifact_refuses_a_reset(p05: tuple[TestClient, str, dict[str, Any]]) -> None:
    from amt.artifacts import quick_quiz as qq

    c, sid, _ = p05
    quiz = qq.build(CUR.item("prob-ie-c3"), "en", 1)
    _session(c, sid).add_artifact(quiz)
    assert _post(c, sid, quiz.artifact_id, kind="reset").status_code == 422


def test_unknown_artifact_and_ended_session(p05: tuple[TestClient, str, dict[str, Any]]) -> None:
    c, sid, payload = p05
    assert _post(c, sid, "a_00000000", boundary=1, closed=False, direction="larger").status_code == 404
    c.post(f"/api/sessions/{sid}/end")
    assert (
        _post(c, sid, payload["artifact_id"], boundary=1, closed=False, direction="larger").status_code == 410
    )


def test_partial_does_not_feed_wrong_streak_but_incorrect_does_in_a_free_session() -> None:
    c = TestClient(create_app(BASE))
    sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    art = make()
    _session(c, sid).add_artifact(art)
    _post(c, sid, art.artifact_id, boundary=-3, closed=False, direction="larger")  # partial
    sig = [e for e in _session(c, sid).tutor.events if e["event"] == "signal"]
    assert sig == []
    _post(c, sid, art.artifact_id, boundary=2, closed=False, direction="larger")  # incorrect
    sig = [e for e in _session(c, sid).tutor.events if e["event"] == "signal"]
    assert [(e["signal_id"], e["counter_value"]) for e in sig] == [("wrong_streak", 1)]


def test_p05_rung_4_message_streams_show_solution(tmp_path: Path) -> None:
    """The scripted rung 4 message carries show_solution: it is built at rung 4 and draws the ray."""
    c = TestClient(create_app(BASE))
    sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    shown: list[dict[str, Any]] = []
    for _ in range(9):
        r = c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"})
        shown += [d for n, d in _sse(r.text) if n == "artifact" and d["mode"] == "show_solution"]
    assert len(shown) == 1 and shown[0]["shown"]["direction"] == "smaller"
    assert not [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_failed"]


def test_a_refused_build_logs_artifact_failed_with_a_reason_code_and_no_payload(tmp_path: Path) -> None:
    """A scripted number-line pointing at an unknown bank item is refused: artifact_failed, no payload (the text stays)."""
    import copy

    doc = copy.deepcopy(yaml.safe_load((BASE.data_dir / "mock_replies.yaml").read_text(encoding="utf-8")))
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == "P05")
    sc["steps"][0]["messages"][0]["artifact"] = {
        "template": "number-line",
        "mode": "mark_solution",
        "from_problem": "prob-ie-nope",
    }
    (tmp_path / "mock_replies.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    (tmp_path / "teacher_strings.yaml").write_text(
        (BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    c = TestClient(create_app(replace(BASE, data_dir=tmp_path)))
    sid = c.post("/api/sessions", json={"persona_id": "P05", "lang": "en"}).json()["session_id"]
    parts = _sse(c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).text)
    assert ("artifact_failed", {"reason_code": "params_invalid"}) in parts
    assert "artifact" not in [n for n, _ in parts]
    failed = [e for e in _session(c, sid).tutor.events if e["event"] == "artifact_failed"]
    assert [(e["template_id"], e["reason_code"]) for e in failed] == [("number-line", "params_invalid")]
