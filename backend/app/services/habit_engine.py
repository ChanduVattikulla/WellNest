from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Literal, Protocol
from zoneinfo import ZoneInfo

HabitDirection = Literal["build", "reduce"]
HabitStatus = Literal["active", "paused", "archived"]
TrackingType = Literal["binary", "quantity", "duration", "frequency", "avoidance", "routine"]
ScheduleType = Literal["daily", "weekdays", "custom_weekly", "weekly_target"]


class ScheduleVersionLike(Protocol):
    """Structural interface for a habit schedule version (ORM or snapshot)."""

    effective_from: date
    effective_to: date | None
    tracking_type: str
    target_value: Decimal | None
    unit: str | None
    routine_steps: list[dict[str, Any]] | None
    schedule_type: str
    schedule_days: list[int]
    weekly_target_count: int | None


class PausePeriodLike(Protocol):
    """Structural interface for a habit pause period (ORM or snapshot)."""

    paused_from: date
    paused_to: date | None


class HabitLogLike(Protocol):
    """Structural interface for a habit log (ORM or snapshot)."""

    log_date: date
    completed: bool
    value: Decimal | None
    routine_progress: dict[str, bool] | None


class HabitLike(Protocol):
    """Structural interface for a habit (ORM or snapshot)."""

    direction: str
    status: str
    start_date: date
    end_date: date | None
    archived_from: date | None


@dataclass(frozen=True)
class ScheduleVersionSnapshot:
    """Pure in-memory schedule version for unit tests and engine evaluation."""

    effective_from: date
    effective_to: date | None = None
    tracking_type: TrackingType = "binary"
    target_value: Decimal | None = None
    unit: str | None = None
    routine_steps: list[dict[str, Any]] | None = None
    schedule_type: ScheduleType = "daily"
    schedule_days: list[int] = field(default_factory=list)
    weekly_target_count: int | None = None


@dataclass(frozen=True)
class PausePeriodSnapshot:
    """Pure in-memory pause period for unit tests and engine evaluation."""

    paused_from: date
    paused_to: date | None = None


@dataclass(frozen=True)
class HabitLogSnapshot:
    """Pure in-memory habit log for unit tests and engine evaluation."""

    log_date: date
    completed: bool
    value: Decimal | None = None
    routine_progress: dict[str, bool] | None = None


@dataclass(frozen=True)
class HabitSnapshot:
    """Pure in-memory habit definition for unit tests and engine evaluation."""

    direction: HabitDirection
    status: HabitStatus
    start_date: date
    end_date: date | None = None
    archived_from: date | None = None


@dataclass(frozen=True)
class ScheduleEditDecision:
    """Result of evaluating a schedule/tracking edit against date boundary rules."""

    mode: Literal["none", "update_in_place", "create_new_version"]
    effective_from: date
    close_previous_at: date | None = None


@dataclass(frozen=True)
class WeeklyProgressSummary:
    """Progress within a single ISO week (Monday..Sunday)."""

    week_start: date
    week_end: date
    completed_count: int
    target_count: int
    remaining_count: int
    is_week_complete: bool


@dataclass(frozen=True)
class ChallengeProgressSummary:
    """Progress summary for time-limited challenges or ended habits."""

    is_challenge: bool
    challenge_days: int | None
    start_date: date
    end_date: date | None
    completed_days: int
    scheduled_days_total: int
    scheduled_days_elapsed: int
    remaining_scheduled_days: int
    completion_rate: float
    has_ended: bool


@dataclass(frozen=True)
class HabitMetrics:
    """Computed streaks, completion rate, today eligibility, and challenge metrics."""

    eval_end: date
    is_due_today: bool
    is_paused_today: bool
    pause_starts_tomorrow: bool
    archived_starts_tomorrow: bool
    current_streak: int
    longest_streak: int
    completion_rate: float
    weekly_progress: WeeklyProgressSummary | None = None
    challenge_summary: ChallengeProgressSummary | None = None


def get_today_local(timezone_name: str, now_utc: datetime | None = None) -> date:
    """Return the user's current calendar date in their IANA timezone."""
    current = now_utc or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(ZoneInfo(timezone_name)).date()


def get_iso_week_bounds(target_date: date) -> tuple[date, date]:
    """Return (Monday, Sunday) dates for the ISO week containing target_date."""
    monday = target_date - timedelta(days=target_date.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def get_schedule_version_for_date(
    versions: Sequence[ScheduleVersionLike],
    target_date: date,
) -> ScheduleVersionLike | None:
    """Return the schedule version covering target_date, or None if before start."""
    for version in versions:
        if version.effective_from <= target_date and (
            version.effective_to is None or target_date <= version.effective_to
        ):
            return version
    return None


def get_current_open_schedule_version(
    versions: Sequence[ScheduleVersionLike],
) -> ScheduleVersionLike:
    """Return the open-ended schedule version (effective_to is None)."""
    for version in versions:
        if version.effective_to is None:
            return version
    if versions:
        return max(versions, key=lambda v: v.effective_from)
    raise ValueError("Habit has no schedule versions.")


def is_paused_on(pause_periods: Sequence[PausePeriodLike], target_date: date) -> bool:
    """Return True iff target_date falls within any pause period [paused_from, paused_to]."""
    for pause in pause_periods:
        if pause.paused_from <= target_date and (
            pause.paused_to is None or target_date <= pause.paused_to
        ):
            return True
    return False


def is_day_scheduled(version: ScheduleVersionLike, target_date: date) -> bool:
    """Return True if target_date is a scheduled day under the given schedule version."""
    if version.schedule_type == "daily":
        return True
    if version.schedule_type == "weekdays":
        return target_date.weekday() < 5
    if version.schedule_type == "custom_weekly":
        return target_date.weekday() in set(version.schedule_days or [])
    if version.schedule_type == "weekly_target":
        return True
    raise ValueError(f"Unsupported schedule_type: {version.schedule_type}")


def _step_identifier(step: dict[str, Any] | str, idx: int) -> tuple[str, str, bool]:
    if isinstance(step, str):
        return f"step_{idx + 1}", step.strip(), True
    step_id = str(step.get("id") or f"step_{idx + 1}")
    title = str(step.get("title") or step.get("label") or step_id)
    required = bool(step.get("required", True))
    return step_id, title, required


def normalize_routine_progress(
    routine_steps: Sequence[dict[str, Any] | str] | None,
    routine_progress: dict[str, bool] | Sequence[str] | Sequence[bool] | None,
) -> dict[str, bool]:
    """Normalize routine progress payload into canonical {step_id: bool} mapping."""
    if not routine_steps:
        return {}

    steps_meta = [_step_identifier(step, idx) for idx, step in enumerate(routine_steps)]
    result: dict[str, bool] = {}

    if routine_progress is None:
        return {step_id: False for step_id, _, _ in steps_meta}

    if isinstance(routine_progress, dict):
        for step_id, title, _ in steps_meta:
            if step_id in routine_progress:
                result[step_id] = bool(routine_progress[step_id])
            elif title in routine_progress:
                result[step_id] = bool(routine_progress[title])
            else:
                result[step_id] = False
        return result

    if isinstance(routine_progress, (list, tuple)):
        if all(isinstance(item, bool) for item in routine_progress):
            for idx, (step_id, _, _) in enumerate(steps_meta):
                result[step_id] = (
                    bool(routine_progress[idx]) if idx < len(routine_progress) else False
                )
            return result

        completed_keys = {str(item) for item in routine_progress}
        for step_id, title, _ in steps_meta:
            result[step_id] = step_id in completed_keys or title in completed_keys
        return result

    return {step_id: False for step_id, _, _ in steps_meta}


def evaluate_log_completion(
    *,
    direction: str,
    tracking_type: str,
    target_value: Decimal | float | int | None = None,
    routine_steps: Sequence[dict[str, Any] | str] | None = None,
    completed: bool | None = None,
    value: Decimal | float | int | None = None,
    routine_progress: dict[str, bool] | Sequence[str] | Sequence[bool] | None = None,
) -> bool:
    """Evaluate whether a daily log satisfies the habit's completion rule."""
    if tracking_type in ("binary", "avoidance"):
        return bool(completed)

    if tracking_type in ("quantity", "duration", "frequency"):
        if value is None or target_value is None:
            return False
        dec_value = Decimal(str(value))
        dec_target = Decimal(str(target_value))
        if direction == "build":
            return dec_value >= dec_target
        if direction == "reduce":
            return dec_value <= dec_target
        raise ValueError(f"Unsupported direction: {direction}")

    if tracking_type == "routine":
        if not routine_steps:
            return False
        normalized = normalize_routine_progress(routine_steps, routine_progress)
        steps_meta = [_step_identifier(step, idx) for idx, step in enumerate(routine_steps)]
        required_ids = [step_id for step_id, _, required in steps_meta if required]
        if not required_ids:
            return any(normalized.values())
        return all(normalized.get(step_id, False) for step_id in required_ids)

    raise ValueError(f"Unsupported tracking_type: {tracking_type}")


def compute_eval_end(habit: HabitLike, today_local: date) -> date:
    """Compute inclusive evaluation end date: min(today_local, end_date, archived_from - 1)."""
    candidates = [today_local]
    if habit.end_date is not None:
        candidates.append(habit.end_date)
    if habit.archived_from is not None:
        candidates.append(habit.archived_from - timedelta(days=1))
    return min(candidates)


def compute_pause_start_date(today_local: date, has_log_today: bool) -> date:
    """Post-log pause starts tomorrow so today's log and dashboard status remain valid."""
    return today_local + timedelta(days=1) if has_log_today else today_local


def compute_resume_action(
    open_pause_from: date,
    today_local: date,
) -> Literal["delete", "close"]:
    """Return 'delete' if zero paused days elapsed yet, else 'close' at yesterday."""
    return "delete" if open_pause_from >= today_local else "close"


def compute_archive_effective_from(today_local: date, has_log_today: bool) -> date:
    """Post-log archive takes effect tomorrow so today's log remains valid."""
    return today_local + timedelta(days=1) if has_log_today else today_local


def _steps_equal(
    existing: Sequence[dict[str, Any]] | None,
    candidate: Sequence[dict[str, Any]] | None,
) -> bool:
    return (existing or None) == (candidate or None)


def _decimal_equal(a: Decimal | None, b: Decimal | None) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return Decimal(str(a)) == Decimal(str(b))


def compute_schedule_edit_transition(
    *,
    habit_start_date: date,
    current_version: ScheduleVersionLike,
    new_tracking_type: str,
    new_target_value: Decimal | None,
    new_unit: str | None,
    new_routine_steps: list[dict[str, Any]] | None,
    new_schedule_type: str,
    new_schedule_days: list[int],
    new_weekly_target_count: int | None,
    today_local: date,
    has_log_today: bool,
) -> ScheduleEditDecision:
    """Determine if a habit edit creates a new schedule version and its exact effective_from."""
    unchanged = (
        current_version.tracking_type == new_tracking_type
        and _decimal_equal(current_version.target_value, new_target_value)
        and (current_version.unit or None) == (new_unit or None)
        and _steps_equal(current_version.routine_steps, new_routine_steps)
        and current_version.schedule_type == new_schedule_type
        and sorted(current_version.schedule_days or []) == sorted(new_schedule_days)
        and current_version.weekly_target_count == new_weekly_target_count
    )
    if unchanged:
        return ScheduleEditDecision(mode="none", effective_from=current_version.effective_from)

    # Future-starting habit or an already-pending future schedule version updates in place.
    if habit_start_date > today_local or current_version.effective_from > today_local:
        return ScheduleEditDecision(
            mode="update_in_place",
            effective_from=current_version.effective_from,
        )

    involves_weekly_target = (
        current_version.schedule_type == "weekly_target" or new_schedule_type == "weekly_target"
    )
    if involves_weekly_target:
        if today_local.isoweekday() == 1 and not has_log_today:
            next_effective_from = today_local
        else:
            days_until_monday = 7 - today_local.weekday()
            next_effective_from = today_local + timedelta(days=days_until_monday)
    else:
        next_effective_from = today_local + timedelta(days=1) if has_log_today else today_local

    if current_version.effective_from == next_effective_from:
        return ScheduleEditDecision(
            mode="update_in_place",
            effective_from=next_effective_from,
        )

    return ScheduleEditDecision(
        mode="create_new_version",
        effective_from=next_effective_from,
        close_previous_at=next_effective_from - timedelta(days=1),
    )


def _compute_weekly_target_metrics(
    *,
    habit: HabitLike,
    versions: Sequence[ScheduleVersionLike],
    pause_periods: Sequence[PausePeriodLike],
    logs_by_date: dict[date, HabitLogLike],
    today_local: date,
    eval_end: date,
) -> tuple[int, int, float, WeeklyProgressSummary | None]:
    """Compute weekly_target streak (ISO weeks), longest streak, rate, and current week."""
    if eval_end < habit.start_date:
        current_version = get_current_open_schedule_version(versions)
        weekly_summary = None
        if current_version.schedule_type == "weekly_target":
            mon, sun = get_iso_week_bounds(today_local)
            target = current_version.weekly_target_count or 1
            weekly_summary = WeeklyProgressSummary(
                week_start=mon,
                week_end=sun,
                completed_count=0,
                target_count=target,
                remaining_count=target,
                is_week_complete=False,
            )
        return 0, 0, 0.0, weekly_summary

    first_monday, _ = get_iso_week_bounds(habit.start_date)
    last_monday, _ = get_iso_week_bounds(eval_end)

    streak = 0
    longest_streak = 0
    completed_weeks = 0
    eligible_weeks = 0
    current_week_summary: WeeklyProgressSummary | None = None

    today_monday, today_sunday = get_iso_week_bounds(today_local)

    week_start = first_monday
    while week_start <= last_monday:
        week_end = week_start + timedelta(days=6)
        version = get_schedule_version_for_date(versions, max(week_start, habit.start_date))
        if version is None or version.schedule_type != "weekly_target":
            # Reset contiguous weekly streak if this ISO week was day-based.
            streak = 0
            week_start += timedelta(days=7)
            continue

        target_count = version.weekly_target_count or 1
        span_start = max(week_start, habit.start_date)
        span_end = min(week_end, eval_end)

        active_days: list[date] = []
        cursor = span_start
        while cursor <= span_end:
            if not is_paused_on(pause_periods, cursor):
                active_days.append(cursor)
            cursor += timedelta(days=1)

        completed_on_active = sum(
            1 for d in active_days if (log := logs_by_date.get(d)) is not None and log.completed
        )

        is_in_progress_week = eval_end == today_local and week_start == today_monday
        if week_start == today_monday:
            remaining = max(0, target_count - completed_on_active)
            current_week_summary = WeeklyProgressSummary(
                week_start=today_monday,
                week_end=today_sunday,
                completed_count=completed_on_active,
                target_count=target_count,
                remaining_count=remaining,
                is_week_complete=completed_on_active >= target_count,
            )

        if len(active_days) == 0:
            # Fully paused week: freeze streak and exclude from denominator.
            pass
        elif is_in_progress_week:
            # Current in-progress ISO week never breaks prior streak before Sunday ends.
            if completed_on_active >= target_count:
                streak += 1
                longest_streak = max(longest_streak, streak)
                completed_weeks += 1
                eligible_weeks += 1
        elif len(active_days) < 7:
            # Partially paused week or partial start/end week:
            # credit if full target reached on active days, else freeze without breaking streak.
            if completed_on_active >= target_count:
                streak += 1
                longest_streak = max(longest_streak, streak)
                completed_weeks += 1
                eligible_weeks += 1
        else:
            # Full 7 active days week that has concluded.
            eligible_weeks += 1
            if completed_on_active >= target_count:
                streak += 1
                longest_streak = max(longest_streak, streak)
                completed_weeks += 1
            else:
                streak = 0

        week_start += timedelta(days=7)

    rate = round((completed_weeks / eligible_weeks) * 100.0, 1) if eligible_weeks > 0 else 0.0
    return streak, longest_streak, rate, current_week_summary


def _compute_day_based_metrics(
    *,
    habit: HabitLike,
    versions: Sequence[ScheduleVersionLike],
    pause_periods: Sequence[PausePeriodLike],
    logs_by_date: dict[date, HabitLogLike],
    today_local: date,
    eval_end: date,
) -> tuple[int, int, float]:
    """Compute day-based streak, longest streak, and completion rate over [start_date, eval_end]."""
    if eval_end < habit.start_date:
        return 0, 0, 0.0

    streak = 0
    longest_streak = 0
    scheduled_count = 0
    completed_scheduled_count = 0

    cursor = habit.start_date
    while cursor <= eval_end:
        version = get_schedule_version_for_date(versions, cursor)
        if version is None:
            cursor += timedelta(days=1)
            continue

        if version.schedule_type == "weekly_target":
            # Day-based streak resets across a weekly_target segment; handled cleanly per segment.
            streak = 0
            cursor += timedelta(days=1)
            continue

        paused = is_paused_on(pause_periods, cursor)
        scheduled = is_day_scheduled(version, cursor)
        log = logs_by_date.get(cursor)
        completed = bool(log is not None and log.completed)

        if paused:
            # Paused day freezes streak and is excluded from completion rate denominator.
            cursor += timedelta(days=1)
            continue

        if scheduled:
            is_in_progress_today = cursor == today_local and eval_end == today_local
            if not is_in_progress_today or completed:
                scheduled_count += 1
                if completed:
                    completed_scheduled_count += 1

            if completed:
                streak += 1
                longest_streak = max(longest_streak, streak)
            elif not is_in_progress_today:
                streak = 0

        cursor += timedelta(days=1)

    rate = (
        round((completed_scheduled_count / scheduled_count) * 100.0, 1)
        if scheduled_count > 0
        else 0.0
    )
    return streak, longest_streak, rate


def is_habit_due_on_dashboard(
    *,
    habit: HabitLike,
    versions: Sequence[ScheduleVersionLike],
    pause_periods: Sequence[PausePeriodLike],
    logs_by_date: dict[date, HabitLogLike],
    target_date: date,
) -> bool:
    """Evaluate whether a habit belongs on Today's Checklist on target_date."""
    if target_date < habit.start_date:
        return False
    if habit.end_date is not None and target_date > habit.end_date:
        return False
    if habit.archived_from is not None and target_date >= habit.archived_from:
        return False
    if is_paused_on(pause_periods, target_date):
        return False

    if target_date in logs_by_date:
        return True

    version = get_schedule_version_for_date(versions, target_date)
    if version is None:
        return False

    if version.schedule_type == "weekly_target":
        target_count = version.weekly_target_count or 1
        week_start, week_end = get_iso_week_bounds(target_date)
        span_start = max(week_start, habit.start_date)
        span_end = min(week_end, target_date)
        completed_this_week = 0
        cursor = span_start
        while cursor <= span_end:
            if not is_paused_on(pause_periods, cursor):
                log = logs_by_date.get(cursor)
                if log is not None and log.completed:
                    completed_this_week += 1
            cursor += timedelta(days=1)
        return completed_this_week < target_count

    return is_day_scheduled(version, target_date)


def _compute_challenge_summary(
    *,
    habit: HabitLike,
    versions: Sequence[ScheduleVersionLike],
    pause_periods: Sequence[PausePeriodLike],
    logs_by_date: dict[date, HabitLogLike],
    today_local: date,
    eval_end: date,
    completion_rate: float,
    challenge_days: int | None,
) -> ChallengeProgressSummary | None:
    if habit.end_date is None and challenge_days is None:
        return None

    is_challenge = challenge_days is not None or habit.end_date is not None
    total_scheduled = 0
    elapsed_scheduled = 0
    completed_days = 0
    remaining_scheduled = 0

    end_bound = habit.end_date or eval_end
    cursor = habit.start_date
    while cursor <= end_bound:
        if habit.archived_from is not None and cursor >= habit.archived_from:
            break
        version = get_schedule_version_for_date(versions, cursor)
        if version is None:
            version = get_current_open_schedule_version(versions)
        paused = is_paused_on(pause_periods, cursor)
        scheduled = (
            is_day_scheduled(version, cursor) if version.schedule_type != "weekly_target" else True
        )
        if not paused and scheduled:
            total_scheduled += 1
            if cursor <= eval_end:
                elapsed_scheduled += 1
                log = logs_by_date.get(cursor)
                if log is not None and log.completed:
                    completed_days += 1
            else:
                remaining_scheduled += 1
        cursor += timedelta(days=1)

    has_ended = habit.end_date is not None and today_local > habit.end_date
    return ChallengeProgressSummary(
        is_challenge=is_challenge,
        challenge_days=challenge_days,
        start_date=habit.start_date,
        end_date=habit.end_date,
        completed_days=completed_days,
        scheduled_days_total=total_scheduled,
        scheduled_days_elapsed=elapsed_scheduled,
        remaining_scheduled_days=remaining_scheduled,
        completion_rate=completion_rate,
        has_ended=has_ended,
    )


def compute_habit_metrics(
    *,
    habit: HabitLike,
    versions: Sequence[ScheduleVersionLike],
    pause_periods: Sequence[PausePeriodLike],
    logs: Sequence[HabitLogLike],
    today_local: date,
    challenge_days: int | None = None,
) -> HabitMetrics:
    """Compute all schedule-aware metrics for a habit as of today_local."""
    sorted_versions = sorted(versions, key=lambda v: v.effective_from)
    logs_by_date = {log.log_date: log for log in logs}
    eval_end = compute_eval_end(habit, today_local)

    is_paused_today = is_paused_on(pause_periods, today_local)
    tomorrow = today_local + timedelta(days=1)
    pause_starts_tomorrow = (
        not is_paused_today
        and habit.status == "paused"
        and any(
            p.paused_from == tomorrow and (p.paused_to is None or p.paused_to >= tomorrow)
            for p in pause_periods
        )
    )
    archived_starts_tomorrow = (
        habit.status == "archived"
        and habit.archived_from is not None
        and habit.archived_from == tomorrow
    )

    is_due_today = is_habit_due_on_dashboard(
        habit=habit,
        versions=sorted_versions,
        pause_periods=pause_periods,
        logs_by_date=logs_by_date,
        target_date=today_local,
    )

    active_version = get_schedule_version_for_date(sorted_versions, max(eval_end, habit.start_date))
    if active_version is None:
        active_version = get_current_open_schedule_version(sorted_versions)

    weekly_progress: WeeklyProgressSummary | None = None
    if active_version.schedule_type == "weekly_target":
        current_streak, longest_streak, completion_rate, weekly_progress = (
            _compute_weekly_target_metrics(
                habit=habit,
                versions=sorted_versions,
                pause_periods=pause_periods,
                logs_by_date=logs_by_date,
                today_local=today_local,
                eval_end=eval_end,
            )
        )
    else:
        current_streak, longest_streak, completion_rate = _compute_day_based_metrics(
            habit=habit,
            versions=sorted_versions,
            pause_periods=pause_periods,
            logs_by_date=logs_by_date,
            today_local=today_local,
            eval_end=eval_end,
        )

    challenge_summary = _compute_challenge_summary(
        habit=habit,
        versions=sorted_versions,
        pause_periods=pause_periods,
        logs_by_date=logs_by_date,
        today_local=today_local,
        eval_end=eval_end,
        completion_rate=completion_rate,
        challenge_days=challenge_days,
    )

    return HabitMetrics(
        eval_end=eval_end,
        is_due_today=is_due_today,
        is_paused_today=is_paused_today,
        pause_starts_tomorrow=pause_starts_tomorrow,
        archived_starts_tomorrow=archived_starts_tomorrow,
        current_streak=current_streak,
        longest_streak=longest_streak,
        completion_rate=completion_rate,
        weekly_progress=weekly_progress,
        challenge_summary=challenge_summary,
    )


def build_calendar_history(
    *,
    habit: HabitLike,
    versions: Sequence[ScheduleVersionLike],
    pause_periods: Sequence[PausePeriodLike],
    logs: Sequence[HabitLogLike],
    today_local: date,
) -> list[dict[str, Any]]:
    """Build per-day calendar history entries from habit.start_date through eval_end."""
    sorted_versions = sorted(versions, key=lambda v: v.effective_from)
    logs_by_date = {log.log_date: log for log in logs}
    eval_end = compute_eval_end(habit, today_local)
    if eval_end < habit.start_date:
        return []

    history: list[dict[str, Any]] = []
    cursor = habit.start_date
    while cursor <= eval_end:
        version = get_schedule_version_for_date(sorted_versions, cursor)
        paused = is_paused_on(pause_periods, cursor)
        scheduled = is_day_scheduled(version, cursor) if version is not None else False
        log = logs_by_date.get(cursor)
        completed = bool(log is not None and log.completed)
        partial = bool(log is not None and not log.completed)
        history.append(
            {
                "date": cursor,
                "scheduled": scheduled,
                "paused": paused,
                "completed": completed,
                "partial": partial,
                "log": log,
            }
        )
        cursor += timedelta(days=1)
    return history
