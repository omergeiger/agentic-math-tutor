"""QA adversarial tests for quick-quiz (cycle 28 gate). D-S10-01 to D-S10-05 are fixed (cycle 29); their tests are plain tests."""

from __future__ import annotations

import json
import re
import signal
import time
from typing import Any

import pytest

from amt.artifacts import quick_quiz as qq
from amt.artifacts.registry import ArtifactError, validate_params
from test_quick_quiz import ALLOW, MC_ITEM, SA_ITEM, _bank

REVEAL_RUNGS_REFUSED = [1, 2, 3]


@pytest.mark.parametrize("item", [MC_ITEM, SA_ITEM])
@pytest.mark.parametrize("rung", REVEAL_RUNGS_REFUSED)
def test_reveal_mode_refused_below_rung_4_for_every_item_kind(item: dict[str, Any], rung: int) -> None:
    with pytest.raises(ArtifactError) as e:
        qq.build(item, "en", rung, mode="reveal_answer")
    assert e.value.reason_code == "mode_not_allowed_at_rung"


def test_unknown_mode_and_rung_zero_are_refused() -> None:
    with pytest.raises(ArtifactError):
        qq.build(MC_ITEM, "en", 1, mode="auto_solve")
    with pytest.raises(ArtifactError):
        qq.build(MC_ITEM, "en", 0)


def test_no_answer_value_in_any_client_payload_below_rung_4() -> None:
    for it in _bank():
        canon = str((it.get("answer") or {}).get("canonical", ""))
        stem = json.dumps(it["statement"], ensure_ascii=False)
        for rung in (1, 2, 3):
            try:
                art = qq.build(it, "en", rung)
            except ArtifactError:
                continue
            payload = json.dumps(art.render(), ensure_ascii=False)
            assert "reveal" not in payload
            # Opaque random tokens (a_<hex8>, o_<hex6>) can contain a short numeric canonical by chance (e.g. "100"):
            # they carry no answer, so strip them before the substring check (flaky false positive otherwise).
            payload = re.sub(r"\b[ao]_[0-9a-f]+\b", "", payload)
            if (
                art.mode == "short_answer" and len(canon) >= 3 and canon not in stem
            ):  # MC options legitimately contain the key text
                assert canon not in payload, it["id"]


def test_wrong_input_shape_is_refused_and_not_counted() -> None:
    mc = qq.build(MC_ITEM, "en", 1)
    with pytest.raises(ArtifactError):
        mc.submit(ALLOW, answer="x = 2")  # typed answer to a multiple choice
    sa = qq.build(SA_ITEM, "en", 2)
    with pytest.raises(ArtifactError):
        sa.submit(ALLOW, option_id="o_abc")
    assert mc.attempts == 0 and sa.attempts == 0


def test_tokens_are_fresh_per_artifact_and_not_the_curriculum_ids() -> None:
    a, b = qq.build(MC_ITEM, "en", 1), qq.build(MC_ITEM, "en", 1)
    assert a.artifact_id != b.artifact_id
    assert not {o[0] for o in a.options} & {o[0] for o in b.options}
    assert not {o[0] for o in a.options} & {"a", "b", "c"}


def test_event_has_only_allow_listed_fields_and_no_student_text() -> None:
    art = qq.build(SA_ITEM, "en", 2)
    _, ev = art.submit(ALLOW, answer="STUDENTTEXT")
    assert set(ev) - {"event"} <= ALLOW["artifact_event"]
    assert "STUDENTTEXT" not in json.dumps(ev)


# ----- fixed defects (formerly strict xfail) -----------------------------------------------------------------------


class _Timeout(Exception):
    pass


def _alarm(_s: int, _f: object) -> None:
    raise _Timeout


def test_huge_exponent_answer_is_cheap() -> None:
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(2)
    try:
        t = time.monotonic()
        qq.answers_match("1e9999999", "1")
        assert time.monotonic() - t < 1
    finally:
        signal.alarm(0)


def test_equivalent_equation_forms_are_accepted() -> None:
    assert qq.answers_match("y = 1 + 2x", "y = 2x + 1")


@pytest.mark.parametrize(
    "params",
    [
        {"schema_version": "0.1", "mode": "multiple_choice", "source": "inline"},  # inline needs stem
        {
            "schema_version": "0.1",
            "mode": "multiple_choice",
            "source": "choices",
            "stem": "x",
        },  # choices: no stem
        {"schema_version": "0.1", "mode": "multiple_choice", "stem": "see http://evil.example"},
    ],
)
def test_spec_schema_constraints(params: dict[str, Any]) -> None:
    with pytest.raises(ArtifactError):
        validate_params("quick-quiz", params)


def test_event_carries_kind_and_attempt() -> None:
    _, ev = qq.build(SA_ITEM, "en", 2).submit(ALLOW, answer="1")
    assert ev.get("kind") == "answer_submitted" and ev.get("attempt_n") == 1


def test_repr_does_not_expose_the_key() -> None:
    assert "150" not in repr(qq.build(SA_ITEM, "en", 2))
    assert "True" not in repr(qq.build(MC_ITEM, "en", 1))


def test_equation_equivalence_and_non_equivalence() -> None:
    assert qq.answers_match("2x + 1 = y", "y = 2x + 1")
    assert qq.answers_match("y = 3(x - 1)", "y = 3x - 3")
    assert qq.answers_match("2y = 4x + 2", "y = 2x + 1")
    assert not qq.answers_match("y = 2x + 2", "y = 2x + 1")
    assert not qq.answers_match("y = x/3 + 1/3", "y = 3x - 13")
    assert not qq.answers_match("y = (((x^4)^4)^4)^4", "y = x")  # bounded, refused cheaply


def test_numeric_strings_with_exponents_or_underscores_are_not_numbers() -> None:
    assert not qq.answers_match("1e3", "1000")
    assert not qq.answers_match("1_0", "10")
    assert qq.answers_match("0,5", "1/2")


# ----- cycle 29 re-gate probes ---------------------------------------------------------------------------------------


def _cheap(fn: Any, limit: float = 0.5) -> None:
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(2)
    try:
        t = time.monotonic()
        fn()
        assert time.monotonic() - t < limit
    finally:
        signal.alarm(0)


@pytest.mark.parametrize(
    "given",
    [
        "1" * 64 + "!",
        ("1" * 30 + ".") * 6,
        " " * 199 + "1",
        "9" * 30 + "/" + "9" * 30,
        "y=" + "-" * 190 + "x",
        "y=" + "(" * 19 + "x" + ")" * 19,
        "y=" + "(" * 60 + "x" + ")" * 60,
        "y=" + "x^4*" * 45 + "x",
        "y=" + "x" * 190,
        "y=" + "9" * 190,
        "y=(((x^4)^4)^4)^4",
        "y=x^99999999999",
        "2^2^2^2^2^2=y",
        "x/0=y",
        "0^0=y",
    ],
)
def test_hostile_answers_are_cheap_and_never_crash(given: str) -> None:
    _cheap(lambda: qq.answers_match(given, "y = 2x + 1"))
    _cheap(lambda: qq.answers_match(given, "150"))


def test_stem_pattern_is_not_a_redos_vector() -> None:
    for stem in ["a" * 190 + "htt", "a" * 199 + "\n", "\n" * 199, "H" * 199]:
        _cheap(lambda stem=stem: _try_stem(stem))


def _try_stem(stem: str) -> None:
    try:
        validate_params(
            "quick-quiz", {"schema_version": "0.1", "mode": "short_answer", "source": "inline", "stem": stem}
        )
    except ArtifactError:
        pass


def test_equation_equivalence_has_no_false_positives_on_nearby_forms() -> None:
    for wrong in ["x = 2", "y = 2x - 1", "y = 2x", "y = x^2 + 1", "x = x", "0 = 0", "y = 2x + 1 + x - x + 1"]:
        assert not qq.answers_match(wrong, "y = 2x + 1"), wrong
    assert not qq.answers_match("x^2 = 4", "x = 2")
    assert not qq.answers_match("x = 2", "x^2 = 4")
    assert not qq.answers_match("x > 3", "x >= 3")
    assert not qq.answers_match("y == x", "y = x")


def test_event_is_content_free_for_every_path() -> None:
    for item, kw in [(MC_ITEM, {"option_id": None}), (SA_ITEM, {"answer": "SECRETTYPED 77"})]:
        art = qq.build(item, "en", 2)
        if "option_id" in kw:
            kw = {"option_id": art.options[1][0]}
        _, ev = art.submit(ALLOW, **kw)
        dumped = json.dumps(ev)
        assert "SECRETTYPED" not in dumped and "o_" not in dumped and "WHYKEY" not in dumped
        assert set(ev) - {"event"} <= ALLOW["artifact_event"]
        assert ev["mc_id"] in (None, "MC-one", "MC-two")


def test_locked_after_correct_and_attempts_count() -> None:
    art = qq.build(SA_ITEM, "en", 2)
    art.submit(ALLOW, answer="1")
    art.submit(ALLOW, answer="150")
    assert art.attempts == 2 and art.locked
    with pytest.raises(ArtifactError):
        art.submit(ALLOW, answer="150")


def test_worked_example_gate_is_server_side_only() -> None:
    import pathlib

    import amt

    root = pathlib.Path(amt.__file__).parent
    users = [
        p.name
        for p in root.rglob("*.py")
        if "worked_example=" in p.read_text(encoding="utf-8") and "artifacts" not in p.parts
    ]
    # Cycle 14: the quiz is wired. The one caller is the gateway step in the API route, which derives the flag from the
    # server-side tutor mode only; no request model has a field for it (see test_quiz_wiring.py).
    assert users == ["routes.py"], users
    routes = (root / "api" / "routes.py").read_text(encoding="utf-8")
    assert re.findall(r"worked_example=([^,\n#]+)", routes) == ["in_worked_example"]
    assert re.findall(r"in_worked_example = ([^#\n]+)", routes) == ["state.mode == WORKED_EXAMPLE  "]
    for rung in (1, 2, 3):
        with pytest.raises(ArtifactError):
            qq.build(MC_ITEM, "en", rung, mode="reveal_answer")
        art = qq.build(MC_ITEM, "en", rung, mode="reveal_answer", worked_example=True)
        assert art.render()["mode"] == "reveal_answer"


def test_worked_example_does_not_unlock_unknown_modes_or_skip_validation() -> None:
    with pytest.raises(ArtifactError):
        qq.build(MC_ITEM, "en", 1, mode="auto_solve", worked_example=True)
    bad = {**MC_ITEM, "artifact": {"template": "number-line"}}
    with pytest.raises(ArtifactError):
        qq.build(bad, "en", 1, mode="reveal_answer", worked_example=True)


# Cycle 29 re-gate defects D-S10-07 to D-S10-09, fixed in cycle 14 (formerly strict xfail).


def test_unicode_minus_is_accepted() -> None:
    assert qq.answers_match("−5", "-5")
    assert qq.answers_match("y = 2x − 1", "y = 2x - 1")


@pytest.mark.parametrize("given,canonical", [("1 2", "12"), ("2*3", "23"), ("1,000", "1")])
def test_normalisation_does_not_create_false_positives(given: str, canonical: str) -> None:
    assert not qq.answers_match(given, canonical)


def test_stem_rejects_www_and_other_link_forms() -> None:
    with pytest.raises(ArtifactError):
        validate_params(
            "quick-quiz",
            {
                "schema_version": "0.1",
                "mode": "short_answer",
                "source": "inline",
                "stem": "see www.evil.example",
            },
        )


# ---- D-G44-06 / AC-23.4: inequality equivalence (alg-8-inequality-1var) -------------------------------------------------
@pytest.mark.parametrize(
    "given,canonical",
    [
        ("3 < x", "x > 3"),
        ("x > 3", "3 < x"),
        ("x > 3", "x > 3"),
        ("3<=x", "x>=3"),
        ("x >= 3", "3 <= x"),
        ("-3 > x", "x < -3"),
        ("x < -3", "-3 > x"),
        ("3 ≤ x", "x >= 3"),  # typographic <= from paste
        ("x ≥ 3", "x >= 3"),
        ("2x > 6", "x > 3"),  # scaled, same solution set
        ("-x < -3", "x > 3"),  # negative scale flips the relation
        ("x + 1 > 4", "x > 3"),
    ],
)
def test_equivalent_inequalities_match(given: str, canonical: str) -> None:
    assert qq.answers_match(given, canonical), (given, canonical)


@pytest.mark.parametrize(
    "given,canonical",
    [
        ("x < 3", "x > 3"),  # wrong direction
        ("3 > x", "x > 3"),  # reordered without flipping the sign
        ("x >= 3", "x > 3"),  # strictness differs
        ("3 <= x", "x > 3"),
        ("x > 4", "x > 3"),  # wrong bound
        ("3 < x", "x > 4"),
        ("x > -3", "x > 3"),
        ("-x > -3", "x > 3"),  # negative scale without the flip
        ("x > 3 > 1", "x > 3"),  # two relations
        ("x = 3", "x > 3"),  # an equation is not an inequality
        ("x >", "x > 3"),
        ("3 < x", "3"),
    ],
)
def test_inequalities_with_wrong_bound_or_direction_do_not_match(given: str, canonical: str) -> None:
    assert not qq.answers_match(given, canonical), (given, canonical)


def test_inequality_check_marks_the_reordered_answer_correct_in_a_quiz() -> None:
    art = qq.QuizArtifact("a1", "short_answer", "en", "stem", canonical="x > 3")
    result, _ = art.submit(ALLOW, answer="3 < x")
    assert result == "correct"
    art = qq.QuizArtifact("a2", "short_answer", "en", "stem", canonical="x > 3")
    assert art.submit(ALLOW, answer="3 > x")[0] == "incorrect"
