"""quick-quiz server side: schema gate, rung gating, distractor rule, no key in the client payload, content-free events."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from random import Random
from typing import Any

import pytest

from amt.artifacts import quick_quiz as qq
from amt.artifacts.registry import SHARED_DIR, ArtifactError, manifest, modes, schema, validate_params
from amt.config import Config
from amt.curriculum.loader import Curriculum

ROOT = Config().curriculum_dir
CUR = Curriculum(ROOT, Config().curriculum_version)
ALLOW = CUR.event_allow_list
MC_ITEM: dict[str, Any] = {
    "id": "x1",
    "format": "multiple_choice",
    "statement": {"he": "פתרו $x + 1 = 3$", "en": "Solve $x + 1 = 3$"},
    "answer": {"type": "number", "canonical": "2"},
    "choices": [
        {"id": "a", "label": {"latex": "x = 2"}, "correct": True, "mc_id": None, "why": "WHYKEY"},
        {
            "id": "b",
            "label": {"he": "שלילי $-2$", "en": "negative $-2$"},
            "correct": False,
            "mc_id": "MC-one",
            "why": "WHYKEY",
        },
        {"id": "c", "label": {"latex": "x = 4"}, "correct": False, "mc_id": "MC-two", "why": "WHYKEY"},
    ],
    "artifact": {"template": "quick-quiz", "source": "choices"},
}
SA_ITEM: dict[str, Any] = {
    "id": "x2",
    "format": "free_response",
    "statement": {"he": "כמה?", "en": "How much?"},
    "answer": {"type": "number", "canonical": "150"},
    "artifact": {"template": "quick-quiz", "mode": "short_answer"},
}


def _bank() -> list[dict[str, Any]]:
    return [
        i
        for i in CUR._bank.values()  # noqa: SLF001
        if (i.get("artifact") or {}).get("template") == "quick-quiz"
    ]


def test_manifest_and_schema_are_consistent() -> None:
    for tid in manifest():
        assert (SHARED_DIR / f"{tid}.schema.json").exists()
        assert schema(tid)["$id"] == tid
    ms = modes("quick-quiz")
    assert set(ms) == {"multiple_choice", "short_answer", "reveal_answer"}
    assert all(m.reveals_method for m in ms.values() if m.reveals_solution)  # Amendment 1 invariant
    assert [m.id for m in ms.values() if m.reveals_solution] == ["reveal_answer"]


@pytest.mark.parametrize(
    "params",
    [
        {"schema_version": "0.1", "mode": "multiple_choice"},
        {"schema_version": "0.1", "mode": "short_answer", "answer_type": "number", "unit_key": "unit.shekel"},
        {
            "schema_version": "0.1",
            "mode": "multiple_choice",
            "source": "inline",
            "stem": "Pick $x$",
            "options": [{"label": "a"}, {"label": "b"}],
            "correct_index": 1,
        },
    ],
)
def test_valid_params(params: dict[str, Any]) -> None:
    assert validate_params("quick-quiz", params) == params


@pytest.mark.parametrize(
    "params",
    [
        {"mode": "multiple_choice"},  # no schema_version
        {"schema_version": "0.2", "mode": "multiple_choice"},
        {"schema_version": "0.1", "mode": "essay"},
        {"schema_version": "0.1", "mode": "short_answer", "html": "<b>x</b>"},  # unknown field
        {"schema_version": "0.1", "mode": "short_answer", "unit_key": "Unit.Shekel"},
        {"schema_version": "0.1", "mode": "multiple_choice", "stem": "<script>"},
        {"schema_version": "0.1", "mode": "multiple_choice", "stem": "x" * 201},
        {"schema_version": "0.1", "mode": "multiple_choice", "options": [{"label": "only one"}]},
        {"schema_version": "0.1", "mode": "multiple_choice", "options": [{"label": "a"}] * 5},
        {"schema_version": "0.1", "mode": "multiple_choice", "correct_index": 4},
        {"schema_version": "0.1", "mode": "multiple_choice", "correct_index": True},
        "not an object",
    ],
)
def test_invalid_params_are_refused(params: Any) -> None:
    with pytest.raises(ArtifactError) as e:
        validate_params("quick-quiz", params)
    assert e.value.reason_code == "params_invalid"


def test_unknown_template_is_template_not_allowed() -> None:
    with pytest.raises(ArtifactError) as e:
        validate_params("flying-carpet", {})
    assert e.value.reason_code == "template_not_allowed"


def test_item_for_another_template_is_refused() -> None:
    with pytest.raises(ArtifactError) as e:
        qq.build({**MC_ITEM, "artifact": {"template": "number-line"}}, "en", 1)
    assert e.value.reason_code == "template_not_allowed"


@pytest.mark.parametrize(
    ("item", "mode", "rung", "ok"),
    [
        (MC_ITEM, "multiple_choice", 1, True),  # MC item: from rung 1
        (
            {**MC_ITEM, "format": "free_response"},
            "multiple_choice",
            1,
            False,
        ),  # free-response item: from rung 2
        ({**MC_ITEM, "format": "free_response"}, "multiple_choice", 2, True),
        (SA_ITEM, "short_answer", 1, False),
        (SA_ITEM, "short_answer", 2, True),
        (MC_ITEM, "reveal_answer", 3, False),
        (MC_ITEM, "reveal_answer", 4, True),
    ],
)
def test_rung_gating(item: dict[str, Any], mode: str, rung: int, ok: bool) -> None:
    if ok:
        assert qq.build(item, "en", rung, mode=mode).mode == mode
    else:
        with pytest.raises(ArtifactError) as e:
            qq.build(item, "en", rung, mode=mode)
        assert e.value.reason_code == "mode_not_allowed_at_rung"


def test_distractor_rule_refuses_unmapped_distractor_and_two_keys() -> None:
    bad = json.loads(json.dumps(MC_ITEM))
    bad["choices"][2]["mc_id"] = None
    with pytest.raises(ArtifactError, match="params_invalid"):
        qq.build(bad, "en", 1)
    two = json.loads(json.dumps(MC_ITEM))
    two["choices"][1]["correct"] = True
    with pytest.raises(ArtifactError, match="params_invalid"):
        qq.build(two, "en", 1)


def test_client_payload_never_carries_the_key() -> None:
    art = qq.build(MC_ITEM, "he", 1)
    payload = json.dumps(art.render(), ensure_ascii=False)
    for forbidden in ("correct", "mc_id", "MC-one", "MC-two", "WHYKEY", '"a"', "answer", "canonical"):
        assert forbidden not in payload
    assert [o["label"] for o in art.render()["options"]] == ["$x = 2$", "שלילי $-2$", "$x = 4$"]
    assert all(o["option_id"].startswith("o_") for o in art.render()["options"])
    assert "reveal" not in art.render()
    sa = qq.build(SA_ITEM, "en", 2)
    assert "150" not in json.dumps(sa.render())


def test_whole_bank_builds_and_payloads_hide_the_key() -> None:
    items = _bank()
    assert len(items) >= 20
    built = 0
    for it in items:
        try:
            art = qq.build(it, "en", 2)
        except ArtifactError:
            continue  # multi-part answers etc. are covered by the open item, never crash
        built += 1
        payload = json.dumps(art.render())
        assert '"correct"' not in payload and "mc_id" not in payload and '"why"' not in payload
        for c in it.get("choices") or []:
            if c.get("mc_id"):
                assert c["mc_id"] not in payload
    assert built >= 20


def test_choice_events_are_ids_enums_and_counts_only() -> None:
    art = qq.build(MC_ITEM, "en", 1)
    wrong = next(o for o in art.options if not o[2])
    result, ev = art.submit(ALLOW, option_id=wrong[0])
    assert result == "incorrect" and not art.locked
    assert ev == {
        "event": "artifact_event",
        "template_id": "quick-quiz",
        "kind": "answer_submitted",
        "result": "incorrect",
        "attempt_n": 1,
        "step_index": None,
        "mc_id": ev["mc_id"],
    }
    assert ev["mc_id"] in {"MC-one", "MC-two"}
    right = next(o for o in art.options if o[2])
    result, ev = art.submit(ALLOW, option_id=right[0])
    assert result == "correct" and art.locked and art.attempts == 2
    assert ev["attempt_n"] == 2 and ev["mc_id"] is None
    assert set(ev) == {"event", "template_id", "kind", "result", "attempt_n", "step_index", "mc_id"}
    assert not any(tok in json.dumps(ev) for tok, _, _ in art.options)
    with pytest.raises(ArtifactError):  # locked after a correct answer
        art.submit(ALLOW, option_id=right[0])


def test_unknown_option_token_is_refused_and_not_counted() -> None:
    art = qq.build(MC_ITEM, "en", 1)
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, option_id="a")  # the curriculum choice id is not a token
    assert art.attempts == 0


def test_short_answer_equivalent_numbers_and_wrong_value() -> None:
    art = qq.build(SA_ITEM, "en", 2)
    assert art.submit(ALLOW, answer="wrong")[0] == "incorrect"
    assert art.submit(ALLOW, answer=" 150.0 ")[0] == "correct"
    half = qq.build({**SA_ITEM, "answer": {"type": "number", "canonical": "1/2"}}, "en", 2)
    assert half.submit(ALLOW, answer="0.5")[0] == "correct"
    with pytest.raises(ArtifactError):
        qq.build(SA_ITEM, "en", 2).submit(ALLOW, answer="   ")
    with pytest.raises(ArtifactError):
        qq.build(SA_ITEM, "en", 2).submit(ALLOW, answer="9" * 201)


def test_shuffle_changes_order_not_mapping() -> None:
    labels = {o[1]: o[2] for o in qq.build(MC_ITEM, "en", 1).options}
    orders = set()
    for seed in range(8):
        art = qq.build(MC_ITEM, "en", 1, shuffle=True, rng=Random(seed))  # noqa: S311
        orders.add(tuple(o[1] for o in art.options))
        assert {o[1]: o[2] for o in art.options} == labels
    assert len(orders) > 1


def test_reveal_answer_shows_the_key_only_at_rung_4() -> None:
    art = qq.build(MC_ITEM, "en", 4, mode="reveal_answer")
    assert art.render()["reveal"] == "$x = 2$"
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, option_id="o_x")
    sa = qq.build(SA_ITEM, "en", 4, mode="reveal_answer")
    assert sa.render()["reveal"] == "$150$"


def test_nothing_is_logged_or_written(
    caplog: pytest.LogCaptureFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    with caplog.at_level(logging.DEBUG):
        art = qq.build(SA_ITEM, "en", 2)
        art.submit(ALLOW, answer="SECRETANSWER123")
    assert "SECRETANSWER123" not in caplog.text and caplog.text == ""
    assert list(tmp_path.iterdir()) == []


def test_event_allow_list_has_only_coded_fields() -> None:
    assert {"template_id", "result"} <= ALLOW["artifact_event"]


def test_common_error_is_incorrect_with_its_mc_id() -> None:
    """D-S10-12 (ladder doc 6c): a short-answer common error is `incorrect` and still carries its mc_id."""
    item = {
        **SA_ITEM,
        "common_errors": [{"mc_id": "MC-swap", "wrong_answer": "y = 3x - 13", "derivation": "d"}],
    }
    art = qq.build({**item, "answer": {"type": "equation", "canonical": "y = 3x + 1"}}, "en", 2)
    result, ev = art.submit(ALLOW, answer="y = 3*x - 13")
    assert result == "incorrect" and ev["result"] == "incorrect" and ev["mc_id"] == "MC-swap"
    assert not art.locked
    assert art.submit(ALLOW, answer="y = 1 + 3x")[0] == "correct"


def test_same_misconception_gives_same_result_and_mc_id_in_both_modes() -> None:
    """6c test (a): the same misconception through multiple_choice and short_answer is identical in result and mc_id."""
    mc = qq.build(MC_ITEM, "en", 1)
    wrong = next(o for o in mc.options if o[1].startswith("negative"))
    r_mc, e_mc = mc.submit(ALLOW, option_id=wrong[0])
    sa_item = {
        **SA_ITEM,
        "answer": {"type": "number", "canonical": "2"},
        "common_errors": [{"mc_id": "MC-one", "wrong_answer": "-2", "derivation": "d"}],
    }
    r_sa, e_sa = qq.build(sa_item, "en", 2).submit(ALLOW, answer="-2")
    assert (r_mc, e_mc["result"], e_mc["mc_id"]) == (r_sa, e_sa["result"], e_sa["mc_id"])
    assert r_sa == "incorrect" and e_sa["mc_id"] == "MC-one"


def test_unmatched_wrong_short_answer_is_incorrect_without_mc_id() -> None:
    sa_item = {**SA_ITEM, "common_errors": [{"mc_id": "MC-one", "wrong_answer": "-2", "derivation": "d"}]}
    result, ev = qq.build(sa_item, "en", 2).submit(ALLOW, answer="999")
    assert (result, ev["result"], ev["mc_id"]) == ("incorrect", "incorrect", None)


def test_no_quick_quiz_event_is_ever_partial_over_all_bank_items() -> None:
    """6c test (b): single-answer items yield only correct or incorrect, whatever is typed or picked."""
    seen = 0
    for item in _bank():
        try:
            probe = qq.build(item, "en", 4)
        except ArtifactError:
            continue
        if probe.mode == "reveal_answer":
            continue
        if probe.mode == "multiple_choice":
            tries: list[tuple[int, str]] = [(i, "") for i in range(len(probe.options))]
        else:
            guesses = ["0", "-1", "x", "1/2", "banana", probe.canonical] + [w for w, _ in probe.common_errors]
            tries = [(-1, g) for g in guesses if g.strip()]
        for idx, guess in tries:
            art = qq.build(item, "en", 4)  # fresh each time: a correct answer locks the artifact
            if idx >= 0:
                _, ev = art.submit(ALLOW, option_id=art.options[idx][0])
            else:
                _, ev = art.submit(ALLOW, answer=guess)
            assert ev["result"] in {"correct", "incorrect"}
            seen += 1
    assert seen > 0


def test_short_answer_common_error_advances_wrong_streak_by_one() -> None:
    """6c test (c): the route feeds `result == correct` to the engine, so a common error counts as one wrong answer."""
    from amt.tutor.agent import TutorAgent
    from amt.tutor.state import TutorState

    agent = TutorAgent(_NoBook(), CUR)  # type: ignore[arg-type]
    sa_item = {**SA_ITEM, "common_errors": [{"mc_id": "MC-one", "wrong_answer": "-2", "derivation": "d"}]}
    art = qq.build(sa_item, "en", 2)
    st = TutorState()
    result, _ = art.submit(ALLOW, answer="-2")
    agent.engine("standard").on_artifact_answer(st, result == "correct")
    assert st.signals.wrong_streak == 1
    assert [e["counter_value"] for e in st.events if e["event"] == "signal"] == [1]


class _NoBook:
    def has(self, _: str) -> bool:
        return False


def test_teacher_row_is_name_plus_result_only() -> None:
    art = qq.build(MC_ITEM, "en", 1)
    wrong = next(o for o in art.options if not o[2])
    _, ev = art.submit(ALLOW, option_id=wrong[0])
    row = qq.teacher_row(ev, "Quick quiz")
    assert row == {"row": "artifact_interaction", "template": "Quick quiz", "result_label": "wrong"}
    assert "MC-" not in json.dumps(row)
    assert (
        qq.teacher_row({"event": "artifact_failed", "template_id": "quick-quiz"}, "Q")["result_label"]
        == "failed_to_render"  # v0.8 result_label_map
    )
    assert (
        qq.teacher_row({"event": "artifact_event", "kind": "reset", "result": "none"}, "Q")["result_label"]
        == "reset"
    )
    for kind in ("interaction", "step_completed"):  # ADR-0007 Amendment 4: no label, so no row
        assert qq.teacher_row({"event": "artifact_event", "kind": kind, "result": "none"}, "Q") is None


@pytest.mark.parametrize("rung", [1, 2, 3, 4])
def test_worked_example_flag_allows_reveal_at_any_rung(rung: int) -> None:
    for item in (MC_ITEM, SA_ITEM):
        art = qq.build(item, "en", rung, mode="reveal_answer", worked_example=True)
        assert "reveal" in art.render()
    for rung_low in (1, 2, 3):
        with pytest.raises(ArtifactError) as e:
            qq.build(MC_ITEM, "en", rung_low, mode="reveal_answer")
        assert e.value.reason_code == "mode_not_allowed_at_rung"


def test_worked_example_does_not_relax_other_modes() -> None:
    with pytest.raises(ArtifactError):
        qq.build(SA_ITEM, "en", 1, worked_example=True)  # short_answer floor still applies
    with pytest.raises(ArtifactError):
        qq.build(MC_ITEM, "en", 0, mode="reveal_answer", worked_example=True)  # rung out of range


def test_no_client_path_sets_worked_example() -> None:
    import inspect

    assert inspect.signature(qq.build).parameters["worked_example"].kind is inspect.Parameter.KEYWORD_ONLY
    assert "worked_example" not in json.dumps(qq.build(MC_ITEM, "en", 1).render())


# ----- D-S10-07 to D-S10-09 (cycle 14) -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "given,canonical",
    [
        ("\u22125", "-5"),  # minus sign
        ("\u201315", "-15"),  # en dash
        ("y = 2x \u2212 1", "y = 2x - 1"),
        ("y = 2\u00d7x + 1", "y = 2*x + 1"),
        ("1\u20442", "0.5"),  # fraction slash
        ("6\u00f73", "2"),  # a fraction is a number
        ("x \u2265 3", "x \u2265 3"),
        ("\u200f-5", "-5"),  # RTL mark pasted in
        ("1,5", "1.5"),
        ("1,000", "1000"),
        ("x > 3", "x>3"),
        (" 3 / 4 ", "0.75"),
        ("$x = 2$", "x=2"),
    ],
)
def test_typographic_variants_match(given: str, canonical: str) -> None:
    assert qq.answers_match(given, canonical)


def test_a_product_is_not_evaluated_into_a_number_answer() -> None:
    assert not qq.answers_match("2\u00b73", "6")
    assert qq.answers_match("2\u00b73", "2*3")


@pytest.mark.parametrize(
    "given,canonical",
    [
        ("1 2", "12"),
        ("2*3", "23"),
        ("1,000", "1"),
        ("1 000", "1000"),
        ("1,00", "100"),
        ("0 5", "05"),
        ("2 3x = 6", "23x = 6"),
        ("1 / 2 3", "1/23"),
        ("x 5", "x5"),
    ],
)
def test_no_false_positive_from_spaces_stars_or_separators(given: str, canonical: str) -> None:
    assert not qq.answers_match(given, canonical)


def test_decimal_comma_and_thousands_are_told_apart() -> None:
    assert qq.answers_match("0,125", "0.125")
    assert qq.answers_match("12,5", "12.5")
    assert not qq.answers_match("1,000", "1")
    assert qq.answers_match("1,000", "1000")
    assert qq.answers_match("12,345", "12345")


def _inline(**extra: Any) -> dict[str, Any]:
    return {"schema_version": "0.1", "mode": "short_answer", "source": "inline", "stem": "ok", **extra}


@pytest.mark.parametrize(
    "stem",
    ["see www.evil.example", "WWW.evil.example", "go to ftp://x", "a://b", "HTTPS://x", "Http x"],
)
def test_stem_and_labels_refuse_every_link_form(stem: str) -> None:
    with pytest.raises(ArtifactError):
        validate_params("quick-quiz", _inline(stem=stem))
    with pytest.raises(ArtifactError):
        validate_params(
            "quick-quiz",
            _inline(mode="multiple_choice", options=[{"label": stem}, {"label": "b"}], correct_index=0),
        )


def test_plain_stems_and_labels_still_validate() -> None:
    validate_params("quick-quiz", _inline(stem="Solve $x + 1 = 3$ www is fine as a word? no dot"))
    validate_params("quick-quiz", _inline(stem="ratio 3:4 and 1/2"))


@pytest.mark.parametrize(
    "n_options,index,ok",
    [
        (2, 0, True),
        (2, 1, True),
        (2, 2, False),
        (3, 2, True),
        (3, 3, False),
        (4, 3, True),
        (4, 4, False),
        (2, -1, False),
    ],
)
def test_correct_index_is_bounded_by_the_option_count(n_options: int, index: int, ok: bool) -> None:
    params = _inline(
        mode="multiple_choice", options=[{"label": f"o{i}"} for i in range(n_options)], correct_index=index
    )
    if ok:
        validate_params("quick-quiz", params)
    else:
        with pytest.raises(ArtifactError):
            validate_params("quick-quiz", params)
