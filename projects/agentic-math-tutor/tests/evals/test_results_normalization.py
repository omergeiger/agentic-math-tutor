"""Unit tests for the single result-normalization boundary (ladder doc v0.6 section 6b, D-S5-03)."""

from __future__ import annotations

import pytest

from amt.tutor.results import is_non_final, is_wrong, normalize_result


@pytest.mark.parametrize(
    ("raw", "canon"),
    [
        ("correct", "correct"), ("pass", "correct"), ("success", "correct"),
        ("incorrect", "incorrect"), ("fail", "incorrect"),
        ("partial", "partial"), ("none", "none"), (None, "none"), (" Fail ", "incorrect"),
    ],
)
def test_normalize_maps_every_word_to_canonical(raw: object, canon: str) -> None:
    assert normalize_result(raw) == canon


@pytest.mark.parametrize("bad", ["wrong", "", "ok", 3])
def test_unknown_values_raise(bad: object) -> None:
    with pytest.raises(ValueError):
        normalize_result(bad)


def test_wrong_is_exactly_incorrect() -> None:
    wrong = {w for w in ["correct", "pass", "success", "incorrect", "fail", "partial", "none", None] if is_wrong(w)}
    assert wrong == {"incorrect", "fail"}


def test_partial_and_none_are_non_final_and_nothing_else() -> None:
    assert [is_non_final(w) for w in ["partial", "none", None, "correct", "pass", "incorrect", "fail"]] == [
        True, True, True, False, False, False, False,
    ]


def test_error_message_never_contains_the_raw_word() -> None:
    with pytest.raises(ValueError) as ei:
        normalize_result("zzwordzz")
    assert "zzwordzz" not in str(ei.value)
