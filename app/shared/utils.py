from datetime import date, timedelta
from typing import List, Tuple


def get_next_monday(d: date) -> date:
    """Return the Monday immediately after the given date.
    If d is already a Monday, return the next Monday (d + 7 days)."""
    days_until_monday = (7 - d.weekday()) % 7
    if days_until_monday == 0:
        days_until_monday = 7
    return d + timedelta(days=days_until_monday)


def get_friday_of_week(monday: date) -> date:
    """Return the Friday of the week starting on monday."""
    return monday + timedelta(days=4)


def calculate_subtask_dates(
    start_date: date,
    workload_days: float,
    week_allowances: List[float],
) -> List[Tuple[date, date, float]]:
    """
    Given a start date, total workload in man-days, and a list of weekly capacities,
    return a list of (subtask_start, subtask_end, days_in_week) tuples.

    The function respects Mon-Fri boundaries and moves to the next Monday if
    capacity for a week is exhausted.
    """
    results: List[Tuple[date, date, float]] = []
    remaining = workload_days
    current_date = start_date
    week_index = 0

    while remaining > 0 and week_index < len(week_allowances):
        capacity = week_allowances[week_index]
        days_this_week = min(remaining, capacity)

        # Find Monday of current week
        days_since_monday = current_date.weekday()  # 0=Mon
        week_monday = current_date - timedelta(days=days_since_monday)
        week_friday = week_monday + timedelta(days=4)

        subtask_start = current_date
        subtask_end = min(
            current_date + timedelta(days=int(days_this_week) - 1),
            week_friday
        )
        # Ensure end is not before start
        if subtask_end < subtask_start:
            subtask_end = subtask_start

        results.append((subtask_start, subtask_end, days_this_week))
        remaining -= days_this_week

        # Move to next Monday
        current_date = get_next_monday(week_friday)
        week_index += 1

    return results


def calculate_story_due_date(last_subtask_end: date) -> date:
    """
    Story due date = the Monday immediately after the last subtask end date.
    This gives the manager time to review before the sprint check.
    """
    return get_next_monday(last_subtask_end)


def split_workload(
    total_wl: float,
    week_allowances: List[float],
) -> List[float]:
    """
    Split total workload across weeks according to capacities.
    Returns list of workload per week (same length as week_allowances).
    """
    result = []
    remaining = total_wl
    for cap in week_allowances:
        used = min(remaining, cap)
        result.append(used)
        remaining -= used
        if remaining <= 0:
            break
    # Pad with zeros if not all weeks were needed
    while len(result) < len(week_allowances):
        result.append(0.0)
    return result
