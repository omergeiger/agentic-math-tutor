"""QA adversarial tests for quick-quiz (cycle 28 gate). `xfail(strict=True)` marks an open defect; it turns red when fixed."""

from __future__ import annotations

import json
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


# ----- open defects (strict xfail) ---------------------------------------------------------------------------------


class _Timeout(Exception):
    pass


def _alarm(_s: int, _f: object) -> None:
    raise _Timeout


@pytest.mark.xfail(strict=True, reason="D-S10-01: 1e9999999 in a short answer burns CPU (Fraction exponent)")
def test_huge_exponent_answer_is_cheap() -> None:
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(2)
    try:
        t = time.monotonic()
        qq.answers_match("1e9999999", "1")
        assert time.monotonic() - t < 1
    finally:
        signal.alarm(0)


@pytest.mark.xfail(strict=True, reason="D-S10-02: equivalent equation forms are not accepted (spec test 4)")
def test_equivalent_equation_forms_are_accepted() -> None:
    assert qq.answers_match("y = 1 + 2x", "y = 2x + 1")


@pytest.mark.xfail(strict=True, reason="D-S10-03: schema lacks the spec allOf and the http check")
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


@pytest.mark.xfail(
    strict=True, reason="D-S10-04: event lacks kind and attempt_n required by the artifact_event allow list"
)
def test_event_carries_kind_and_attempt() -> None:
    _, ev = qq.build(SA_ITEM, "en", 2).submit(ALLOW, answer="1")
    assert ev.get("kind") == "answer_submitted" and ev.get("attempt_n") == 1


@pytest.mark.xfail(
    strict=True, reason="D-S10-05: dataclass repr exposes the answer key and options to any accidental log"
)
def test_repr_does_not_expose_the_key() -> None:
    assert "150" not in repr(qq.build(SA_ITEM, "en", 2))
    assert "True" not in repr(qq.build(MC_ITEM, "en", 1))
