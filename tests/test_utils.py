from datetime import date
import pytest
from app.shared.utils import (
    get_next_monday,
    calculate_subtask_dates,
    calculate_story_due_date,
    split_workload,
)


def test_get_next_monday_from_friday():
    friday = date(2026, 4, 10)  # Friday
    result = get_next_monday(friday)
    assert result == date(2026, 4, 13)  # Monday


def test_get_next_monday_from_monday():
    monday = date(2026, 4, 13)  # Monday
    result = get_next_monday(monday)
    assert result == date(2026, 4, 20)  # Next Monday


def test_calculate_subtask_dates_single_week():
    start = date(2026, 4, 7)  # Tuesday
    dates = calculate_subtask_dates(start, 3.0, [4.0, 3.0, 2.0, 1.5])
    assert len(dates) == 1
    assert dates[0][2] == 3.0  # 3 days in first chunk


def test_calculate_subtask_dates_spans_two_weeks():
    start = date(2026, 4, 7)  # Tuesday
    dates = calculate_subtask_dates(start, 7.0, [4.0, 3.0, 2.0, 1.5])
    assert len(dates) == 2
    assert dates[0][2] == 4.0
    assert dates[1][2] == 3.0


def test_calculate_story_due_date():
    end = date(2026, 4, 11)  # Friday
    result = calculate_story_due_date(end)
    assert result == date(2026, 4, 13)  # Next Monday (wait — 4/11 is Sat, so Mon=4/13)
    # Actually let's recalculate: April 11 2026 is Saturday
    # Next Monday after Saturday = April 13
    assert result.weekday() == 0  # Monday


def test_split_workload_fits_in_two_weeks():
    result = split_workload(6.0, [4.0, 3.0, 2.0, 1.5])
    assert result[0] == 4.0
    assert result[1] == 2.0
    assert result[2] == 0.0


def test_split_workload_zero():
    result = split_workload(0.0, [4.0, 3.0, 2.0, 1.5])
    assert all(v == 0.0 for v in result)
