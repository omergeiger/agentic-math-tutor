"""AC-15.2 / AC-15.3: cohort switch (off, locked in the demo build) and the minimum-group aggregator. Synthetic codes only."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from amt.config import Config, ConfigError, check_locks, load_config
from amt.privacy.aggregate import AggregateAccumulator

CELL = ("lin-eq-1", "g8", "std", "he")


def fill(acc: AggregateAccumulator, n: int, outcome: str = "correct", cell: tuple[str, ...] = CELL) -> None:
    for _ in range(n):
        acc.add_session(*cell, outcome)


def test_off_by_default_and_stores_nothing() -> None:
    assert Config().cohort_learning is False
    assert Config().aggregate_min_group_size == 10
    assert load_config({}).cohort_learning is False
    acc = AggregateAccumulator()
    assert acc.enabled is False and acc.min_group_size == 10
    assert acc.add_session(*CELL, "correct") is False
    assert acc.cells() == [] and not acc._cells


def test_demo_build_refuses_cohort_learning() -> None:
    with pytest.raises(ConfigError, match="cohort_learning"):
        check_locks(replace(Config(), cohort_learning=True))
    with pytest.raises(ConfigError, match="cohort_learning"):
        load_config({"AMT_COHORT_LEARNING": "true"})
    with pytest.raises(ConfigError, match="min_group_size"):
        check_locks(replace(Config(), aggregate_min_group_size=1))
    with pytest.raises(ConfigError, match="at least 10"):
        check_locks(replace(Config(), aggregate_min_group_size=9))


@pytest.mark.parametrize("bad", ["abc", "1.5", "10x", "-3", "0", "9"])
def test_bad_min_group_size_env_fails_closed_with_config_error(bad: str) -> None:
    # D-G44-03-A: no raw ValueError, no silent fallback, never below 10
    with pytest.raises(ConfigError, match="MIN_GROUP_SIZE|min_group_size"):
        load_config({"AMT_AGGREGATE_MIN_GROUP_SIZE": bad})


def test_min_group_size_env_unset_blank_or_valid() -> None:
    assert load_config({}).aggregate_min_group_size == 10
    assert load_config({"AMT_AGGREGATE_MIN_GROUP_SIZE": " "}).aggregate_min_group_size == 10
    assert load_config({"AMT_AGGREGATE_MIN_GROUP_SIZE": "25"}).aggregate_min_group_size == 25


def test_cell_below_minimum_is_neither_written_nor_exposed() -> None:
    acc = AggregateAccumulator(enabled=True)
    fill(acc, 9)
    written: list[dict[str, object]] = []
    assert acc.cells() == []
    assert acc.flush(written.append) == 0 and written == []
    acc.add_session(*CELL, "correct")
    assert len(acc.cells()) == 1


def test_aggregation_is_correct_and_small_cells_stay_hidden() -> None:
    acc = AggregateAccumulator(enabled=True)
    fill(acc, 7, "correct")
    fill(acc, 3, "wrong")
    fill(acc, 4, "correct", ("lin-eq-1", "g8", "std", "en"))  # small cell
    rows = acc.cells()
    assert rows == [
        {
            "skill_id": "lin-eq-1",
            "grade": "g8",
            "track": "std",
            "lang": "he",
            "sessions": 10,
            "outcomes": {"correct": 7, "wrong": 3},
        }
    ]
    sink: list[dict[str, object]] = []
    assert acc.flush(sink.append) == 1 and sink == rows


def test_custom_minimum_group_size() -> None:
    acc = AggregateAccumulator(enabled=True, min_group_size=3)
    fill(acc, 2)
    assert acc.cells() == []
    fill(acc, 1)
    assert acc.cells()[0]["sessions"] == 3
    with pytest.raises(ValueError):
        AggregateAccumulator(min_group_size=1)


def test_output_has_no_content_or_identifiers() -> None:
    acc = AggregateAccumulator(enabled=True)
    fill(acc, 12)
    blob = json.dumps(acc.cells())
    assert set(acc.cells()[0]) == {"skill_id", "grade", "track", "lang", "sessions", "outcomes"}
    assert "session" not in blob.replace('"sessions"', "")
    for bad in ("דנה", "0521234567", "SENTINEL", "time", "persona"):
        assert bad not in blob


@pytest.mark.parametrize("bad", ["דנה 0521234567", "x" * 41, "has space", "", "SENTINEL-Dana"])
def test_free_text_is_rejected(bad: str) -> None:
    acc = AggregateAccumulator(enabled=True)
    with pytest.raises(ValueError):
        acc.add_session(bad, "g8", "std", "he", "correct")
    with pytest.raises(ValueError):
        acc.add_session("lin-eq-1", "g8", "std", "he", bad)
    assert not acc._cells
