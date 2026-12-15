from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.habit import HabitCreateRequest, HabitLogUpsertRequest
from app.services.habit_engine import (
    HabitLogSnapshot,
    HabitSnapshot,
    PausePeriodSnapshot,
    ScheduleVersionSnapshot,
    build_calendar_history,
    compute_archive_effective_from,
    compute_eval_end,
    compute_habit_metrics,
    compute_pause_start_date,
    compute_resume_action,
    compute_schedule_edit_transition,
    evaluate_log_completion,
    get_today_local,
    is_day_scheduled,
    is_paused_on,
    normalize_routine_progress,
)


class TestTrackingTypesAndDirections:
    def test_binary_and_avoidance_completion(self) -> None:
        assert evaluate_log_completion(direction="build", tracking_type="binary", completed=True)
        assert not evaluate_log_completion(
            direction="build", tracking_type="binary", completed=False
        )
        assert evaluate_log_completion(
            direction="reduce", tracking_type="avoidance", completed=True
        )
        assert not evaluate_log_completion(
            direction="reduce", tracking_type="avoidance", completed=False
        )

    def test_quantity_duration_frequency_build_and_reduce(self) -> None:
        # Build: >= target_value
        for ttype in ("quantity", "duration", "frequency"):
            assert evaluate_log_completion(
                direction="build",
                tracking_type=ttype,
                target_value=Decimal("5"),
                value=Decimal("5"),
            )
            assert evaluate_log_completion(
                direction="build",
                tracking_type=ttype,
                target_value=Decimal("5"),
                value=Decimal("7"),
            )
            # Partial progress: completed=False
            assert not evaluate_log_completion(
                direction="build",
                tracking_type=ttype,
                target_value=Decimal("5"),
                value=Decimal("3"),
            )
            assert not evaluate_log_completion(
                direction="build",
                tracking_type=ttype,
                target_value=Decimal("5"),
                value=None,
            )

            # Reduce: <= target_value
            assert evaluate_log_completion(
                direction="reduce",
                tracking_type=ttype,
                target_value=Decimal("3"),
                value=Decimal("0"),
            )
            assert evaluate_log_completion(
                direction="reduce",
                tracking_type=ttype,
                target_value=Decimal("3"),
                value=Decimal("3"),
            )
            assert not evaluate_log_completion(
                direction="reduce",
                tracking_type=ttype,
                target_value=Decimal("3"),
                value=Decimal("4"),
            )

    def test_routine_required_and_optional_steps(self) -> None:
        steps = [
            {"id": "s1", "title": "Hydrate", "required": True},
            {"id": "s2", "title": "Stretch", "required": True},
            {"id": "s3", "title": "Journal", "required": False},
        ]
        # Partial progress (missing required s2) -> False
        assert not evaluate_log_completion(
            direction="build",
            tracking_type="routine",
            routine_steps=steps,
            routine_progress={"s1": True, "s2": False, "s3": True},
        )
        # All required steps complete (optional s3 false) -> True
        assert evaluate_log_completion(
            direction="build",
            tracking_type="routine",
            routine_steps=steps,
            routine_progress={"s1": True, "s2": True, "s3": False},
        )
        # List of completed step IDs
        assert evaluate_log_completion(
            direction="build",
            tracking_type="routine",
            routine_steps=steps,
            routine_progress=["s1", "s2"],
        )
        # List of booleans
        assert evaluate_log_completion(
            direction="build",
            tracking_type="routine",
            routine_steps=steps,
            routine_progress=[True, True, False],
        )
        assert normalize_routine_progress(steps, ["s1"]) == {
            "s1": True,
            "s2": False,
            "s3": False,
        }


class TestDayBasedSchedulesAndStreaks:
    def test_partial_progress_does_not_increment_streak(self) -> None:
        habit = HabitSnapshot(direction="build", status="active", start_date=date(2026, 1, 1))
        version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 1),
            tracking_type="quantity",
            target_value=Decimal("8"),
            unit="glasses",
            schedule_type="daily",
        )
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, 1), completed=True, value=Decimal("8")),
            HabitLogSnapshot(log_date=date(2026, 1, 2), completed=True, value=Decimal("9")),
            # Day 3 partial progress saved as completed=False
            HabitLogSnapshot(log_date=date(2026, 1, 3), completed=False, value=Decimal("4")),
        ]
        # Today is Jan 3 (in progress) -> streak stays 2, does not become 3
        metrics_jan3 = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 3),
        )
        assert metrics_jan3.current_streak == 2
        assert metrics_jan3.longest_streak == 2

        # Next day (Jan 4): Jan 3 was missed (partial only), so streak resets to 0
        metrics_jan4 = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 4),
        )
        assert metrics_jan4.current_streak == 0
        assert metrics_jan4.longest_streak == 2
        assert metrics_jan4.completion_rate == pytest.approx(66.7, abs=0.1)

    def test_weekdays_and_custom_weekly_do_not_break_streak_on_unscheduled_days(self) -> None:
        # 2026-01-05 is Monday, 2026-01-09 is Friday, 2026-01-12 is Monday
        habit = HabitSnapshot(direction="build", status="active", start_date=date(2026, 1, 5))
        weekdays_version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 5),
            schedule_type="weekdays",
        )
        assert is_day_scheduled(weekdays_version, date(2026, 1, 9))  # Fri
        assert not is_day_scheduled(weekdays_version, date(2026, 1, 10))  # Sat
        assert not is_day_scheduled(weekdays_version, date(2026, 1, 11))  # Sun

        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, d), completed=True)
            for d in (5, 6, 7, 8, 9, 12)
        ]
        metrics = compute_habit_metrics(
            habit=habit,
            versions=[weekdays_version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 12),
        )
        assert metrics.current_streak == 6
        assert metrics.longest_streak == 6
        assert metrics.completion_rate == 100.0

        # Custom weekly: Mon (0), Wed (2), Fri (4)
        custom_version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 5),
            schedule_type="custom_weekly",
            schedule_days=[0, 2, 4],
        )
        custom_logs = [
            HabitLogSnapshot(log_date=date(2026, 1, 5), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 7), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 9), completed=True),
        ]
        custom_metrics = compute_habit_metrics(
            habit=habit,
            versions=[custom_version],
            pause_periods=[],
            logs=custom_logs,
            today_local=date(2026, 1, 11),  # Sunday (unscheduled)
        )
        assert custom_metrics.current_streak == 3
        assert custom_metrics.completion_rate == 100.0
        assert not custom_metrics.is_due_today

    def test_frequency_per_day_counts_multi_occurrence_on_single_day(self) -> None:
        habit = HabitSnapshot(direction="reduce", status="active", start_date=date(2026, 1, 1))
        version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 1),
            tracking_type="frequency",
            target_value=Decimal("2"),
            unit="times",
            schedule_type="daily",
        )
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, 1), completed=True, value=Decimal("1")),
            HabitLogSnapshot(log_date=date(2026, 1, 2), completed=True, value=Decimal("2")),
            HabitLogSnapshot(log_date=date(2026, 1, 3), completed=False, value=Decimal("4")),
        ]
        metrics = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 3),
        )
        assert metrics.current_streak == 2


class TestScheduleEditBoundaries:
    def test_metadata_only_edit_returns_none(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="daily",
            new_schedule_days=[],
            new_weekly_target_count=None,
            today_local=date(2026, 1, 10),
            has_log_today=True,
        )
        assert decision.mode == "none"

    def test_day_based_unlogged_today_takes_effect_today(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="weekdays",
            new_schedule_days=[],
            new_weekly_target_count=None,
            today_local=date(2026, 1, 10),
            has_log_today=False,
        )
        assert decision.mode == "create_new_version"
        assert decision.effective_from == date(2026, 1, 10)
        assert decision.close_previous_at == date(2026, 1, 9)

    def test_day_based_logged_today_takes_effect_tomorrow(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="custom_weekly",
            new_schedule_days=[0, 2, 4],
            new_weekly_target_count=None,
            today_local=date(2026, 1, 10),
            has_log_today=True,
        )
        assert decision.mode == "create_new_version"
        assert decision.effective_from == date(2026, 1, 11)
        assert decision.close_previous_at == date(2026, 1, 10)

    def test_same_day_unlogged_version_updates_in_place(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 10), schedule_type="daily")
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 10),
            current_version=v1,
            new_tracking_type="duration",
            new_target_value=Decimal("20"),
            new_unit="minutes",
            new_routine_steps=None,
            new_schedule_type="weekdays",
            new_schedule_days=[],
            new_weekly_target_count=None,
            today_local=date(2026, 1, 10),
            has_log_today=False,
        )
        assert decision.mode == "update_in_place"
        assert decision.effective_from == date(2026, 1, 10)

    def test_future_starting_habit_updates_in_place(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 15), schedule_type="daily")
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 15),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="weekly_target",
            new_schedule_days=[],
            new_weekly_target_count=3,
            today_local=date(2026, 1, 10),
            has_log_today=False,
        )
        assert decision.mode == "update_in_place"
        assert decision.effective_from == date(2026, 1, 15)

    def test_midweek_weekly_target_transition_uses_next_monday(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        # 2026-01-07 is Wednesday -> next Monday is 2026-01-12
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="weekly_target",
            new_schedule_days=[],
            new_weekly_target_count=3,
            today_local=date(2026, 1, 7),
            has_log_today=False,
        )
        assert decision.mode == "create_new_version"
        assert decision.effective_from == date(2026, 1, 12)
        assert decision.close_previous_at == date(2026, 1, 11)

    def test_monday_weekly_target_transition_with_and_without_log(self) -> None:
        v1 = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        # 2026-01-05 is Monday, 0 logs today -> effective today (2026-01-05)
        no_log_decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="weekly_target",
            new_schedule_days=[],
            new_weekly_target_count=4,
            today_local=date(2026, 1, 5),
            has_log_today=False,
        )
        assert no_log_decision.mode == "create_new_version"
        assert no_log_decision.effective_from == date(2026, 1, 5)
        assert no_log_decision.close_previous_at == date(2026, 1, 4)

        # 2026-01-05 is Monday, already logged today -> effective next Monday (2026-01-12)
        logged_decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v1,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="weekly_target",
            new_schedule_days=[],
            new_weekly_target_count=4,
            today_local=date(2026, 1, 5),
            has_log_today=True,
        )
        assert logged_decision.mode == "create_new_version"
        assert logged_decision.effective_from == date(2026, 1, 12)
        assert logged_decision.close_previous_at == date(2026, 1, 11)

    def test_pending_next_monday_version_edited_again_midweek_updates_in_place(self) -> None:
        # User scheduled a change to weekly_target starting next Monday (Jan 12),
        # then edits it again on Thursday (Jan 8) -> updates Jan 12 version in place.
        v_pending = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 12),
            schedule_type="weekly_target",
            weekly_target_count=3,
        )
        decision = compute_schedule_edit_transition(
            habit_start_date=date(2026, 1, 1),
            current_version=v_pending,
            new_tracking_type="binary",
            new_target_value=None,
            new_unit=None,
            new_routine_steps=None,
            new_schedule_type="daily",
            new_schedule_days=[],
            new_weekly_target_count=None,
            today_local=date(2026, 1, 8),
            has_log_today=False,
        )
        assert decision.mode == "update_in_place"
        assert decision.effective_from == date(2026, 1, 12)


class TestPauseResumeAndPostLogPause:
    def test_post_log_pause_keeps_today_valid_and_starts_tomorrow(self) -> None:
        today = date(2026, 1, 10)
        assert compute_pause_start_date(today, has_log_today=False) == today
        assert compute_pause_start_date(today, has_log_today=True) == date(2026, 1, 11)

        habit = HabitSnapshot(direction="paused" if False else "build", status="paused", start_date=date(2026, 1, 8))
        version = ScheduleVersionSnapshot(effective_from=date(2026, 1, 8), schedule_type="daily")
        pauses = [PausePeriodSnapshot(paused_from=date(2026, 1, 11), paused_to=None)]
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, 8), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 9), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 10), completed=True),
        ]

        assert not is_paused_on(pauses, today)
        assert is_paused_on(pauses, date(2026, 1, 11))

        metrics_today = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=pauses,
            logs=logs,
            today_local=today,
        )
        assert metrics_today.is_paused_today is False
        assert metrics_today.pause_starts_tomorrow is True
        assert metrics_today.is_due_today is True
        assert metrics_today.current_streak == 3
        assert metrics_today.completion_rate == 100.0

        # Tomorrow (Jan 11): now paused, not due, streak frozen at 3
        metrics_tomorrow = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=pauses,
            logs=logs,
            today_local=date(2026, 1, 11),
        )
        assert metrics_tomorrow.is_paused_today is True
        assert metrics_tomorrow.pause_starts_tomorrow is False
        assert metrics_tomorrow.is_due_today is False
        assert metrics_tomorrow.current_streak == 3
        assert metrics_tomorrow.completion_rate == 100.0

    def test_resume_deletes_pending_or_same_day_pause_and_closes_elapsed_pause(self) -> None:
        today = date(2026, 1, 10)
        assert compute_resume_action(date(2026, 1, 11), today) == "delete"
        assert compute_resume_action(date(2026, 1, 10), today) == "delete"
        assert compute_resume_action(date(2026, 1, 8), today) == "close"

    def test_day_based_pause_freezes_streak_and_excludes_denominator(self) -> None:
        habit = HabitSnapshot(direction="build", status="active", start_date=date(2026, 1, 1))
        version = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        # Paused Jan 3..Jan 4
        pauses = [PausePeriodSnapshot(paused_from=date(2026, 1, 3), paused_to=date(2026, 1, 4))]
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, 1), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 2), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 5), completed=True),
        ]
        metrics = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=pauses,
            logs=logs,
            today_local=date(2026, 1, 5),
        )
        assert metrics.current_streak == 3
        assert metrics.longest_streak == 3
        assert metrics.completion_rate == 100.0


class TestWeeklyTargetAndPartialIsoWeekPause:
    def test_weekly_target_full_pause_partial_pause_credited_and_frozen(self) -> None:
        # 2026-01-05 is Monday
        habit = HabitSnapshot(direction="build", status="active", start_date=date(2026, 1, 5))
        version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 5),
            schedule_type="weekly_target",
            weekly_target_count=3,
        )
        # Week 1 (Jan 5..11): 3 completions -> streak = 1
        # Week 2 (Jan 12..18): fully paused -> frozen (streak = 1, excluded from denominator)
        # Week 3 (Jan 19..25): paused Fri..Sun (Jan 23..25), 2 completions -> frozen (streak = 1, excluded)
        # Week 4 (Jan 26..Feb 1): paused Fri..Sun (Jan 30..Feb 1), 3 completions -> credited! (streak = 2)
        # Week 5 (Feb 2..8): in-progress on Wed Feb 4 with 1 completion -> doesn't break streak (streak = 2)
        pauses = [
            PausePeriodSnapshot(paused_from=date(2026, 1, 12), paused_to=date(2026, 1, 18)),
            PausePeriodSnapshot(paused_from=date(2026, 1, 23), paused_to=date(2026, 1, 25)),
            PausePeriodSnapshot(paused_from=date(2026, 1, 30), paused_to=date(2026, 2, 1)),
        ]
        logs = [
            # Week 1: 3 logs
            HabitLogSnapshot(log_date=date(2026, 1, 5), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 7), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 9), completed=True),
            # Week 3: 2 logs (< 3 during partial pause)
            HabitLogSnapshot(log_date=date(2026, 1, 19), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 21), completed=True),
            # Week 4: 3 logs (>= 3 during partial pause)
            HabitLogSnapshot(log_date=date(2026, 1, 26), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 27), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 29), completed=True),
            # Week 5: 1 log so far
            HabitLogSnapshot(log_date=date(2026, 2, 2), completed=True),
        ]
        metrics = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=pauses,
            logs=logs,
            today_local=date(2026, 2, 4),
        )
        assert metrics.current_streak == 2
        assert metrics.longest_streak == 2
        # Weeks 1 and 4 are eligible & completed -> 100.0%
        assert metrics.completion_rate == 100.0
        assert metrics.weekly_progress is not None
        assert metrics.weekly_progress.completed_count == 1
        assert metrics.weekly_progress.target_count == 3
        assert metrics.weekly_progress.remaining_count == 2
        assert metrics.is_due_today is True

    def test_weekly_target_met_hides_from_due_today_unless_logged_today(self) -> None:
        habit = HabitSnapshot(direction="build", status="active", start_date=date(2026, 1, 5))
        version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 5),
            schedule_type="weekly_target",
            weekly_target_count=2,
        )
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, 5), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 6), completed=True),
        ]
        # On Wednesday Jan 7, 2/2 already completed -> no longer due today
        metrics_wed = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 7),
        )
        assert metrics_wed.is_due_today is False
        assert metrics_wed.current_streak == 1

    def test_weekly_target_missed_concluded_week_breaks_streak(self) -> None:
        habit = HabitSnapshot(direction="build", status="active", start_date=date(2026, 1, 5))
        version = ScheduleVersionSnapshot(
            effective_from=date(2026, 1, 5),
            schedule_type="weekly_target",
            weekly_target_count=3,
        )
        logs = [
            # Week 1: 3/3
            HabitLogSnapshot(log_date=date(2026, 1, 5), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 6), completed=True),
            HabitLogSnapshot(log_date=date(2026, 1, 7), completed=True),
            # Week 2: only 1/3 with no pause
            HabitLogSnapshot(log_date=date(2026, 1, 12), completed=True),
        ]
        metrics = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 19),
        )
        assert metrics.current_streak == 0
        assert metrics.longest_streak == 1
        assert metrics.completion_rate == 50.0


class TestArchiveEndedAndTimezoneBounds:
    def test_post_log_archive_keeps_today_valid_and_stops_eval_after_today(self) -> None:
        today = date(2026, 1, 5)
        assert compute_archive_effective_from(today, has_log_today=False) == today
        assert compute_archive_effective_from(today, has_log_today=True) == date(2026, 1, 6)

        habit = HabitSnapshot(
            direction="build",
            status="archived",
            start_date=date(2026, 1, 1),
            archived_from=date(2026, 1, 6),
        )
        version = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, d), completed=True)
            for d in range(1, 6)
        ]

        # On Jan 5 (today): archived_from is tomorrow (Jan 6), so today stays valid!
        metrics_today = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=today,
        )
        assert metrics_today.eval_end == date(2026, 1, 5)
        assert metrics_today.archived_starts_tomorrow is True
        assert metrics_today.is_due_today is True
        assert metrics_today.current_streak == 5

        # On Jan 10: eval_end remains capped at archived_from - 1 = Jan 5
        metrics_later = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 10),
        )
        assert metrics_later.eval_end == date(2026, 1, 5)
        assert metrics_later.archived_starts_tomorrow is False
        assert metrics_later.is_due_today is False
        assert metrics_later.current_streak == 5
        assert metrics_later.completion_rate == 100.0
        history = build_calendar_history(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 10),
        )
        assert len(history) == 5

    def test_ended_challenge_eval_end_and_summary(self) -> None:
        habit = HabitSnapshot(
            direction="build",
            status="active",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 10),
        )
        version = ScheduleVersionSnapshot(effective_from=date(2026, 1, 1), schedule_type="daily")
        logs = [
            HabitLogSnapshot(log_date=date(2026, 1, d), completed=True)
            for d in range(1, 9)
        ]
        # Today is Jan 20 -> challenge ended on Jan 10
        assert compute_eval_end(habit, date(2026, 1, 20)) == date(2026, 1, 10)
        metrics = compute_habit_metrics(
            habit=habit,
            versions=[version],
            pause_periods=[],
            logs=logs,
            today_local=date(2026, 1, 20),
            challenge_days=10,
        )
        assert metrics.is_due_today is False
        assert metrics.current_streak == 0  # missed Jan 9 & 10 before end_date
        assert metrics.longest_streak == 8
        assert metrics.completion_rate == 80.0
        assert metrics.challenge_summary is not None
        assert metrics.challenge_summary.has_ended is True
        assert metrics.challenge_summary.completed_days == 8
        assert metrics.challenge_summary.scheduled_days_total == 10
        assert metrics.challenge_summary.remaining_scheduled_days == 0

    def test_timezone_local_date_resolution(self) -> None:
        # 2026-01-10 02:30 UTC is still 2026-01-09 in America/Los_Angeles (-08:00)
        # and already 2026-01-10 in Asia/Tokyo (+09:00).
        instant = datetime(2026, 1, 10, 2, 30, tzinfo=UTC)
        assert get_today_local("UTC", instant) == date(2026, 1, 10)
        assert get_today_local("America/Los_Angeles", instant) == date(2026, 1, 9)
        assert get_today_local("Asia/Tokyo", instant) == date(2026, 1, 10)


class TestSchemaValidation:
    def test_habit_create_schema_validates_tracking_and_schedule_rules(self) -> None:
        # Valid quantity build
        req = HabitCreateRequest(
            name="Drink Water",
            direction="build",
            tracking_type="quantity",
            target_value=Decimal("8"),
            unit="glasses",
            schedule_type="daily",
            challenge_days=30,
        )
        assert req.target_value == Decimal("8")

        # Missing target_value for quantity
        with pytest.raises(ValidationError):
            HabitCreateRequest(name="Water", tracking_type="quantity")

        # target_value == 0 invalid for build, valid for reduce
        with pytest.raises(ValidationError):
            HabitCreateRequest(
                name="Read",
                direction="build",
                tracking_type="duration",
                target_value=Decimal("0"),
            )
        reduce_req = HabitCreateRequest(
            name="Zero Doomscrolling",
            direction="reduce",
            tracking_type="frequency",
            target_value=Decimal("0"),
        )
        assert reduce_req.target_value == Decimal("0")

        # custom_weekly requires non-empty days 0..6
        with pytest.raises(ValidationError):
            HabitCreateRequest(name="Run", schedule_type="custom_weekly", schedule_days=[])
        with pytest.raises(ValidationError):
            HabitCreateRequest(name="Run", schedule_type="custom_weekly", schedule_days=[7])

        # weekly_target requires count 1..7
        with pytest.raises(ValidationError):
            HabitCreateRequest(name="Gym", schedule_type="weekly_target")

        # routine requires at least 1 required step
        with pytest.raises(ValidationError):
            HabitCreateRequest(name="Morning", tracking_type="routine", routine_steps=[])
        routine_req = HabitCreateRequest(
            name="Morning",
            tracking_type="routine",
            routine_steps=["Wash face", "Stretch"],
        )
        assert len(routine_req.routine_steps or []) == 2

        # challenge_days mismatch with end_date
        with pytest.raises(ValidationError):
            HabitCreateRequest(
                name="30d",
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 10),
                challenge_days=30,
            )

    def test_log_upsert_rejects_negative_value(self) -> None:
        with pytest.raises(ValidationError):
            HabitLogUpsertRequest(value=Decimal("-1"))
        valid = HabitLogUpsertRequest(value=Decimal("2.5"), note="Halfway there")
        assert valid.value == Decimal("2.5")
        assert (date(2026, 1, 1) + timedelta(days=29)) == date(2026, 1, 30)
