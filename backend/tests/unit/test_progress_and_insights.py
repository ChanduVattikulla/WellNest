import uuid
from datetime import date, timedelta

from app.services.insights_service import compute_weekly_insights
from app.services.progress_service import (
    HabitLogSnapshot,
    HabitSnapshot,
    MilestoneMetrics,
    PausePeriodSnapshot,
    ScheduleVersionSnapshot,
    build_mood_distribution,
    compute_heatmap_data,
    compute_mood_timeline_data,
    evaluate_habit_stats,
    evaluate_milestone_rules,
)


def _daily_habit(
    *,
    start_date: date,
    end_date: date | None = None,
    archived_from: date | None = None,
    status: str = "active",
    pauses: tuple[PausePeriodSnapshot, ...] = (),
    logs: tuple[HabitLogSnapshot, ...] = (),
    schedule_type: str = "daily",
    schedule_days: list[int] | None = None,
    weekly_target_count: int | None = None,
    name: str = "Morning Walk",
) -> HabitSnapshot:
    return HabitSnapshot(
        id=uuid.uuid4(),
        name=name,
        description=None,
        direction="build",
        status=status,
        start_date=start_date,
        end_date=end_date,
        archived_from=archived_from,
        schedule_versions=(
            ScheduleVersionSnapshot(
                effective_from=start_date,
                effective_to=None,
                tracking_type="binary",
                target_value=None,
                unit=None,
                routine_steps=None,
                schedule_type=schedule_type,
                schedule_days=schedule_days or [],
                weekly_target_count=weekly_target_count,
            ),
        ),
        pause_periods=pauses,
        logs=logs,
    )


def test_milestone_rules_evaluate_strictly_from_real_counts() -> None:
    empty = evaluate_milestone_rules(
        MilestoneMetrics(
            mood_count=0,
            journal_count=0,
            habit_count=0,
            active_days=0,
            breathing_count=0,
            challenge_completed_count=0,
        )
    )
    assert all(not unlocked for _, unlocked in empty.values())

    partial = evaluate_milestone_rules(
        MilestoneMetrics(
            mood_count=1,
            journal_count=0,
            habit_count=1,
            active_days=6,
            breathing_count=1,
            challenge_completed_count=0,
        )
    )
    assert partial["first_mood_checkin"] == (1, True)
    assert partial["first_journal_entry"] == (0, False)
    assert partial["first_habit_created"] == (1, True)
    assert partial["seven_active_days"] == (6, False)
    assert partial["first_breathing_session"] == (1, True)
    assert partial["first_challenge_completed"] == (0, False)

    full = evaluate_milestone_rules(
        MilestoneMetrics(
            mood_count=3,
            journal_count=2,
            habit_count=2,
            active_days=7,
            breathing_count=1,
            challenge_completed_count=1,
        )
    )
    assert all(unlocked for _, unlocked in full.values())


def test_mood_timeline_and_distribution_handle_empty_and_multi_entry_days() -> None:
    d1 = date(2026, 12, 1)
    d2 = date(2026, 12, 3)

    empty = compute_mood_timeline_data(days=7, start_date=d1, end_date=d2, entries=[])
    assert empty.total_entries == 0
    assert empty.overall_average is None
    assert empty.points == []
    assert [item.count for item in empty.distribution] == [0, 0, 0, 0, 0]

    timeline = compute_mood_timeline_data(
        days=7,
        start_date=d1,
        end_date=d2,
        entries=[
            (d1, 2, "Low"),
            (d1, 4, "Good"),
            (d2, 5, "Great"),
        ],
    )
    assert timeline.total_entries == 3
    assert timeline.overall_average == 3.67
    assert len(timeline.points) == 2
    assert timeline.points[0].date == d1
    assert timeline.points[0].average_mood == 3.0
    assert timeline.points[0].min_mood == 2
    assert timeline.points[0].max_mood == 4
    assert timeline.points[0].latest_label == "Good"
    assert [item.count for item in build_mood_distribution([2, 4, 5])] == [0, 1, 0, 1, 1]


def test_heatmap_aggregates_all_activity_types_and_preserves_archived_logs() -> None:
    start = date(2026, 12, 1)
    end = date(2026, 12, 5)
    heatmap = compute_heatmap_data(
        start_date=start,
        end_date=end,
        mood_dates=[date(2026, 12, 1), date(2026, 12, 3)],
        journal_dates=[date(2026, 12, 3)],
        habit_completed_dates=[date(2026, 12, 3), date(2026, 12, 3), date(2026, 12, 5)],
        exercise_dates=[date(2026, 12, 3), date(2026, 12, 3)],
    )
    assert heatmap.days == 5
    assert heatmap.active_days == 3
    assert heatmap.total_activities == 8
    by_day = {item.date: item for item in heatmap.items}
    assert by_day[date(2026, 12, 1)].intensity == 1
    assert by_day[date(2026, 12, 2)].intensity == 0
    assert by_day[date(2026, 12, 3)].total_count == 6
    assert by_day[date(2026, 12, 3)].intensity == 4


def test_habit_stats_freeze_pauses_and_bound_archived_challenges() -> None:
    today = date(2026, 12, 10)
    # 5-day span Dec 6..10, paused on Dec 8 -> 4 scheduled non-paused days
    logs = (
        HabitLogSnapshot(date(2026, 12, 6), True, None, None, None),
        HabitLogSnapshot(date(2026, 12, 7), True, None, None, None),
        HabitLogSnapshot(date(2026, 12, 9), True, None, None, None),
        HabitLogSnapshot(date(2026, 12, 10), True, None, None, None),
    )
    habit = _daily_habit(
        start_date=date(2026, 12, 6),
        pauses=(PausePeriodSnapshot(paused_from=date(2026, 12, 8), paused_to=date(2026, 12, 8)),),
        logs=logs,
    )
    stats = evaluate_habit_stats(habit, today)
    assert stats.scheduled_count == 4
    assert stats.completed_count == 4
    assert stats.completion_rate == 100.0
    assert stats.current_streak == 4
    assert stats.longest_streak == 4

    # Ended challenge with completion counts as challenge_completed
    challenge = _daily_habit(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 5),
        logs=(HabitLogSnapshot(date(2026, 12, 2), True, None, None, None),),
    )
    challenge_stats = evaluate_habit_stats(challenge, today)
    assert challenge_stats.is_challenge is True
    assert challenge_stats.challenge_completed is True
    assert challenge_stats.scheduled_count == 5
    assert challenge_stats.completed_count == 1
    assert challenge_stats.completion_rate == 20.0


def test_weekly_target_habit_partial_pause_and_streak() -> None:
    # Mon Nov 30 .. Sun Dec 13 (2 full ISO weeks)
    today = date(2026, 12, 14)
    habit = _daily_habit(
        start_date=date(2026, 11, 30),
        schedule_type="weekly_target",
        weekly_target_count=3,
        pauses=(PausePeriodSnapshot(paused_from=date(2026, 12, 9), paused_to=date(2026, 12, 13)),),
        logs=(
            # Week 1: 3 completions -> succeeds
            HabitLogSnapshot(date(2026, 11, 30), True, None, None, None),
            HabitLogSnapshot(date(2026, 12, 2), True, None, None, None),
            HabitLogSnapshot(date(2026, 12, 4), True, None, None, None),
            # Week 2: partially paused (Mon-Tue active, 1 completion < 3) -> freezes, keeps streak 1
            HabitLogSnapshot(date(2026, 12, 7), True, None, None, None),
        ),
    )
    stats = evaluate_habit_stats(habit, today)
    assert stats.current_streak == 1
    assert stats.longest_streak == 1


def test_weekly_insights_are_factual_and_never_fabricate_on_empty_data() -> None:
    today = date(2026, 12, 15)
    window_start = today - timedelta(days=6)

    empty = compute_weekly_insights(
        window_start=window_start,
        window_end=today,
        today_local=today,
        mood_entries=[],
        journal_dates=[],
        exercise_dates=[],
        habits=[],
    )
    assert empty.mood_entries_count == 0
    assert empty.average_mood is None
    assert empty.habits_completed_count == 0
    assert empty.most_consistent_habit is None
    assert len(empty.observations) == 1
    assert empty.observations[0].key == "empty_week"

    habit_high = _daily_habit(
        name="Hydrate",
        start_date=window_start,
        logs=tuple(
            HabitLogSnapshot(window_start + timedelta(days=i), True, None, None, None)
            for i in range(6)
        ),
    )
    habit_low = _daily_habit(
        name="Stretch",
        start_date=window_start,
        logs=(HabitLogSnapshot(window_start, True, None, None, None),),
    )

    summary = compute_weekly_insights(
        window_start=window_start,
        window_end=today,
        today_local=today,
        mood_entries=[(window_start, 3), (today, 5)],
        journal_dates=[today],
        exercise_dates=[window_start, today],
        habits=[habit_low, habit_high],
    )
    assert summary.mood_entries_count == 2
    assert summary.average_mood == 4.0
    assert summary.habits_completed_count == 7
    assert summary.journal_entries_count == 1
    assert summary.exercise_sessions_count == 2
    assert summary.most_consistent_habit is not None
    assert summary.most_consistent_habit.name == "Hydrate"
    assert summary.most_consistent_habit.completed_count == 6
    assert summary.most_consistent_habit.scheduled_count == 7
    keys = {obs.key for obs in summary.observations}
    assert {
        "active_days",
        "mood_summary",
        "habit_completions",
        "most_consistent_habit",
        "journal_summary",
        "exercise_summary",
    }.issubset(keys)
