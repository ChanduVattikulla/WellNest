import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.wellness import (
    Achievement,
    Exercise,
    ExerciseLog,
    JournalEntry,
    MoodEntry,
    UserAchievement,
)
from app.schemas.wellness import (
    MOOD_LABELS,
    AchievementItem,
    AchievementsResponse,
    HabitProgressItem,
    HeatmapDayItem,
    HeatmapResponse,
    MoodDistributionItem,
    MoodTimelinePoint,
    MoodTimelineResponse,
    ProgressHabitsResponse,
    ProgressSummaryResponse,
)
from app.utils.time import iso_week_bounds, user_now_and_today

ACHIEVEMENT_SEED_DATA: tuple[dict[str, Any], ...] = (
    {
        "code": "first_mood_checkin",
        "title": "First Mood Check-in",
        "description": "Recorded your first mood check-in.",
        "criteria_type": "mood_count",
        "threshold": 1,
    },
    {
        "code": "first_journal_entry",
        "title": "First Journal Entry",
        "description": "Wrote your first private journal entry.",
        "criteria_type": "journal_count",
        "threshold": 1,
    },
    {
        "code": "first_habit_created",
        "title": "First Habit Created",
        "description": "Created your first custom habit.",
        "criteria_type": "habit_count",
        "threshold": 1,
    },
    {
        "code": "seven_active_days",
        "title": "7 Active Days",
        "description": "Checked in with WellNest on 7 different days.",
        "criteria_type": "active_days",
        "threshold": 7,
    },
    {
        "code": "first_breathing_session",
        "title": "First Breathing Session",
        "description": "Completed your first guided breathing exercise.",
        "criteria_type": "breathing_count",
        "threshold": 1,
    },
    {
        "code": "first_challenge_completed",
        "title": "First Challenge Completed",
        "description": "Reached the end of a timed habit challenge with recorded progress.",
        "criteria_type": "challenge_completed",
        "threshold": 1,
    },
)

_ACHIEVEMENT_ORDER: dict[str, int] = {
    item["code"]: idx for idx, item in enumerate(ACHIEVEMENT_SEED_DATA)
}

_DAY_NAME_TO_INT: dict[str, int] = {
    "0": 0,
    "mon": 0,
    "monday": 0,
    "1": 1,
    "tue": 1,
    "tuesday": 1,
    "2": 2,
    "wed": 2,
    "wednesday": 2,
    "3": 3,
    "thu": 3,
    "thursday": 3,
    "4": 4,
    "fri": 4,
    "friday": 4,
    "5": 5,
    "sat": 5,
    "saturday": 5,
    "6": 6,
    "sun": 6,
    "sunday": 6,
}


# ---------------------------------------------------------------------------
# Pure snapshot dataclasses for decoupled progress & habit evaluation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ScheduleVersionSnapshot:
    effective_from: date
    effective_to: date | None
    tracking_type: str
    target_value: float | None
    unit: str | None
    routine_steps: list[Any] | None
    schedule_type: str
    schedule_days: list[Any]
    weekly_target_count: int | None


@dataclass(frozen=True)
class PausePeriodSnapshot:
    paused_from: date
    paused_to: date | None


@dataclass(frozen=True)
class HabitLogSnapshot:
    log_date: date
    completed: bool
    value: float | None
    routine_progress: dict[str, Any] | list[Any] | None
    note: str | None


@dataclass(frozen=True)
class HabitSnapshot:
    id: uuid.UUID
    name: str
    description: str | None
    direction: str
    status: str
    start_date: date
    end_date: date | None
    archived_from: date | None
    schedule_versions: tuple[ScheduleVersionSnapshot, ...]
    pause_periods: tuple[PausePeriodSnapshot, ...]
    logs: tuple[HabitLogSnapshot, ...]


@dataclass(frozen=True)
class HabitEvalStats:
    current_streak: int
    longest_streak: int
    completed_count: int
    scheduled_count: int
    completion_rate: float
    is_challenge: bool
    challenge_completed: bool


@dataclass(frozen=True)
class MilestoneMetrics:
    mood_count: int
    journal_count: int
    habit_count: int
    active_days: int
    breathing_count: int
    challenge_completed_count: int


# ---------------------------------------------------------------------------
# Pure date / habit / progress computations (unit-testable without DB)
# ---------------------------------------------------------------------------


def normalize_schedule_days(raw_days: list[Any] | None) -> set[int]:
    """Normalize custom_weekly day specifiers (0..6 or weekday names) into ISO weekday ints."""
    if not raw_days:
        return set()
    result: set[int] = set()
    for item in raw_days:
        if isinstance(item, int) and 0 <= item <= 6:
            result.add(item)
        elif isinstance(item, str):
            mapped = _DAY_NAME_TO_INT.get(item.strip().lower())
            if mapped is not None:
                result.add(mapped)
    return result


def habit_eval_end(habit: HabitSnapshot, today_local: date) -> date:
    """Compute inclusive evaluation end date for a habit per architecture.md §5.6."""
    candidates = [today_local]
    if habit.end_date is not None:
        candidates.append(habit.end_date)
    if habit.archived_from is not None:
        candidates.append(habit.archived_from - timedelta(days=1))
    return min(candidates)


def is_paused_on(pause_periods: tuple[PausePeriodSnapshot, ...], day: date) -> bool:
    """Return True iff day falls inside any pause period."""
    for period in pause_periods:
        if period.paused_from <= day and (period.paused_to is None or day <= period.paused_to):
            return True
    return False


def version_for_date(
    versions: tuple[ScheduleVersionSnapshot, ...],
    day: date,
) -> ScheduleVersionSnapshot | None:
    """Return the schedule version covering a calendar date."""
    for version in versions:
        if version.effective_from <= day and (
            version.effective_to is None or day <= version.effective_to
        ):
            return version
    return None


def is_scheduled_on(version: ScheduleVersionSnapshot, day: date) -> bool:
    """Return True if a day-based schedule version expects completion on day."""
    if version.schedule_type == "daily":
        return True
    if version.schedule_type == "weekdays":
        return day.weekday() < 5
    if version.schedule_type == "custom_weekly":
        return day.weekday() in normalize_schedule_days(version.schedule_days)
    # weekly_target habits are evaluated per ISO week rather than fixed days
    return False


def evaluate_habit_stats(
    habit: HabitSnapshot,
    today_local: date,
    *,
    window_start: date | None = None,
    window_end: date | None = None,
) -> HabitEvalStats:
    """Evaluate streaks and completion rates over [start_date, eval_end] or a bounded window."""
    eval_end = habit_eval_end(habit, today_local)
    log_by_date = {log.log_date: log for log in habit.logs}
    is_challenge = habit.end_date is not None
    challenge_completed = bool(
        habit.end_date is not None
        and habit.end_date <= today_local
        and any(
            log.completed and habit.start_date <= log.log_date <= habit.end_date
            for log in habit.logs
        )
    )

    if eval_end < habit.start_date or not habit.schedule_versions:
        return HabitEvalStats(
            current_streak=0,
            longest_streak=0,
            completed_count=0,
            scheduled_count=0,
            completion_rate=0.0,
            is_challenge=is_challenge,
            challenge_completed=challenge_completed,
        )

    rate_start = max(habit.start_date, window_start) if window_start else habit.start_date
    rate_end = min(eval_end, window_end) if window_end else eval_end

    # Compute streaks across the full active span [habit.start_date, eval_end]
    # Walk both day-based segments and ISO-week weekly_target segments cleanly.
    current_streak = 0
    longest_streak = 0
    completed_in_rate = 0
    scheduled_in_rate = 0

    latest_version = (
        version_for_date(habit.schedule_versions, eval_end) or habit.schedule_versions[-1]
    )
    if latest_version.schedule_type == "weekly_target":
        wk_start, _ = iso_week_bounds(habit.start_date)
        running_weeks = 0
        while wk_start <= eval_end:
            wk_end = wk_start + timedelta(days=6)
            span_start = max(wk_start, habit.start_date)
            span_end = min(wk_end, eval_end)
            ver = version_for_date(habit.schedule_versions, span_start) or latest_version
            active_days = [
                span_start + timedelta(days=offset)
                for offset in range((span_end - span_start).days + 1)
                if not is_paused_on(habit.pause_periods, span_start + timedelta(days=offset))
            ]
            completed_days = sum(
                1 for d in active_days if log_by_date.get(d) and log_by_date[d].completed
            )
            target = max(1, ver.weekly_target_count or 1)
            if len(active_days) > 0:
                if completed_days >= target:
                    running_weeks += 1
                    longest_streak = max(longest_streak, running_weeks)
                elif len(active_days) < 7 or wk_end >= today_local:
                    # Partial week pause/boundary or in-progress week freezes without breaking
                    pass
                else:
                    running_weeks = 0

            # Window rate aggregation on active days in [rate_start, rate_end]
            if rate_start <= rate_end and span_end >= rate_start and span_start <= rate_end:
                win_days = [d for d in active_days if rate_start <= d <= rate_end]
                if win_days:
                    win_completed = sum(
                        1 for d in win_days if log_by_date.get(d) and log_by_date[d].completed
                    )
                    # Scheduled denominator prorated for weekly target bounded by active days
                    scheduled_in_rate += min(target, len(win_days))
                    completed_in_rate += min(win_completed, min(target, len(win_days)))

            wk_start += timedelta(days=7)
        current_streak = running_weeks
    else:
        running_days = 0
        total_span = (eval_end - habit.start_date).days + 1
        for offset in range(total_span):
            day = habit.start_date + timedelta(days=offset)
            ver = version_for_date(habit.schedule_versions, day)
            if ver is None:
                continue
            paused = is_paused_on(habit.pause_periods, day)
            if paused:
                continue
            scheduled = is_scheduled_on(ver, day)
            log = log_by_date.get(day)
            completed_today = bool(log and log.completed)

            if scheduled:
                if rate_start <= rate_end and rate_start <= day <= rate_end:
                    scheduled_in_rate += 1
                    if completed_today:
                        completed_in_rate += 1

                if completed_today:
                    running_days += 1
                    longest_streak = max(longest_streak, running_days)
                elif day == today_local and habit.status == "active":
                    # Today is still open; preserve prior streak until day passes
                    pass
                else:
                    running_days = 0
            elif completed_today and rate_start <= rate_end and rate_start <= day <= rate_end:
                # Extra completion on an unscheduled day still counts in completed logs
                completed_in_rate += 1

        current_streak = running_days

    completion_rate = (
        round((completed_in_rate / scheduled_in_rate) * 100.0, 1)
        if scheduled_in_rate > 0
        else 0.0
    )
    return HabitEvalStats(
        current_streak=current_streak,
        longest_streak=longest_streak,
        completed_count=completed_in_rate,
        scheduled_count=scheduled_in_rate,
        completion_rate=completion_rate,
        is_challenge=is_challenge,
        challenge_completed=challenge_completed,
    )


def build_mood_distribution(levels: list[int]) -> list[MoodDistributionItem]:
    """Build 1..5 mood level distribution ordered 1 to 5."""
    counts: dict[int, int] = {lvl: 0 for lvl in range(1, 6)}
    for lvl in levels:
        if 1 <= lvl <= 5:
            counts[lvl] += 1
    return [
        MoodDistributionItem(
            mood_level=lvl,
            mood_label=MOOD_LABELS[lvl],
            count=counts[lvl],
        )
        for lvl in range(1, 6)
    ]


def compute_heatmap_intensity(total_count: int) -> int:
    """Map daily activity count to 0..4 heatmap intensity bucket."""
    if total_count <= 0:
        return 0
    if total_count == 1:
        return 1
    if total_count <= 3:
        return 2
    if total_count <= 5:
        return 3
    return 4


def compute_heatmap_data(
    *,
    start_date: date,
    end_date: date,
    mood_dates: list[date],
    journal_dates: list[date],
    habit_completed_dates: list[date],
    exercise_dates: list[date],
) -> HeatmapResponse:
    """Build a contiguous day-by-day activity heatmap from real activity dates."""
    mood_by_day: dict[date, int] = defaultdict(int)
    journal_by_day: dict[date, int] = defaultdict(int)
    habit_by_day: dict[date, int] = defaultdict(int)
    exercise_by_day: dict[date, int] = defaultdict(int)

    for d in mood_dates:
        mood_by_day[d] += 1
    for d in journal_dates:
        journal_by_day[d] += 1
    for d in habit_completed_dates:
        habit_by_day[d] += 1
    for d in exercise_dates:
        exercise_by_day[d] += 1

    days_count = (end_date - start_date).days + 1
    items: list[HeatmapDayItem] = []
    active_days = 0
    total_activities = 0

    for offset in range(days_count):
        d = start_date + timedelta(days=offset)
        m = mood_by_day[d]
        j = journal_by_day[d]
        h = habit_by_day[d]
        e = exercise_by_day[d]
        total = m + j + h + e
        if total > 0:
            active_days += 1
            total_activities += total
        items.append(
            HeatmapDayItem(
                date=d,
                mood_count=m,
                journal_count=j,
                habit_completions=h,
                exercise_count=e,
                total_count=total,
                intensity=compute_heatmap_intensity(total),
            )
        )

    return HeatmapResponse(
        days=days_count,
        start_date=start_date,
        end_date=end_date,
        active_days=active_days,
        total_activities=total_activities,
        items=items,
    )


def compute_mood_timeline_data(
    *,
    days: int,
    start_date: date,
    end_date: date,
    entries: list[tuple[date, int, str]],
) -> MoodTimelineResponse:
    """Aggregate real mood entries into daily points and overall distribution."""
    grouped: dict[date, list[tuple[int, str]]] = defaultdict(list)
    all_levels: list[int] = []
    for entry_date, level, label in entries:
        grouped[entry_date].append((level, label))
        all_levels.append(level)

    points: list[MoodTimelinePoint] = []
    for d in sorted(grouped.keys()):
        day_entries = grouped[d]
        levels = [item[0] for item in day_entries]
        points.append(
            MoodTimelinePoint(
                date=d,
                average_mood=round(sum(levels) / len(levels), 2),
                entry_count=len(levels),
                min_mood=min(levels),
                max_mood=max(levels),
                latest_label=day_entries[-1][1],
            )
        )

    overall_avg = round(sum(all_levels) / len(all_levels), 2) if all_levels else None
    return MoodTimelineResponse(
        days=days,
        start_date=start_date,
        end_date=end_date,
        total_entries=len(all_levels),
        overall_average=overall_avg,
        points=points,
        distribution=build_mood_distribution(all_levels),
    )


def evaluate_milestone_rules(metrics: MilestoneMetrics) -> dict[str, tuple[int, bool]]:
    """Evaluate all 6 V1 participation milestones strictly from real counts."""
    mapping = {
        "first_mood_checkin": (metrics.mood_count, metrics.mood_count >= 1),
        "first_journal_entry": (metrics.journal_count, metrics.journal_count >= 1),
        "first_habit_created": (metrics.habit_count, metrics.habit_count >= 1),
        "seven_active_days": (metrics.active_days, metrics.active_days >= 7),
        "first_breathing_session": (
            metrics.breathing_count,
            metrics.breathing_count >= 1,
        ),
        "first_challenge_completed": (
            metrics.challenge_completed_count,
            metrics.challenge_completed_count >= 1,
        ),
    }
    return mapping


# ---------------------------------------------------------------------------
# Database loaders (gracefully interoperable with Habit models)
# ---------------------------------------------------------------------------


def load_user_habit_snapshots(
    db: Session,
    user_id: uuid.UUID,
) -> list[HabitSnapshot]:
    """Load all habits + versions + pause periods + logs for user_id cleanly."""
    try:
        from app.models.habit import (
            Habit,
            HabitLog,
            HabitPausePeriod,
            HabitScheduleVersion,
        )
    except ImportError:
        return []

    habits = list(
        db.scalars(
            select(Habit)
            .where(Habit.user_id == user_id)
            .order_by(Habit.created_at.asc())
        ).all()
    )
    if not habits:
        return []

    habit_ids = [h.id for h in habits]
    versions_by_habit: dict[uuid.UUID, list[ScheduleVersionSnapshot]] = defaultdict(list)
    for v in db.scalars(
        select(HabitScheduleVersion)
        .where(
            HabitScheduleVersion.user_id == user_id,
            HabitScheduleVersion.habit_id.in_(habit_ids),
        )
        .order_by(HabitScheduleVersion.effective_from.asc())
    ).all():
        versions_by_habit[v.habit_id].append(
            ScheduleVersionSnapshot(
                effective_from=v.effective_from,
                effective_to=v.effective_to,
                tracking_type=v.tracking_type,
                target_value=float(v.target_value) if v.target_value is not None else None,
                unit=v.unit,
                routine_steps=list(v.routine_steps) if v.routine_steps is not None else None,
                schedule_type=v.schedule_type,
                schedule_days=list(v.schedule_days or []),
                weekly_target_count=v.weekly_target_count,
            )
        )

    pauses_by_habit: dict[uuid.UUID, list[PausePeriodSnapshot]] = defaultdict(list)
    for p in db.scalars(
        select(HabitPausePeriod)
        .where(
            HabitPausePeriod.user_id == user_id,
            HabitPausePeriod.habit_id.in_(habit_ids),
        )
        .order_by(HabitPausePeriod.paused_from.asc())
    ).all():
        pauses_by_habit[p.habit_id].append(
            PausePeriodSnapshot(paused_from=p.paused_from, paused_to=p.paused_to)
        )

    logs_by_habit: dict[uuid.UUID, list[HabitLogSnapshot]] = defaultdict(list)
    for log in db.scalars(
        select(HabitLog)
        .where(
            HabitLog.user_id == user_id,
            HabitLog.habit_id.in_(habit_ids),
        )
        .order_by(HabitLog.log_date.asc())
    ).all():
        logs_by_habit[log.habit_id].append(
            HabitLogSnapshot(
                log_date=log.log_date,
                completed=bool(log.completed),
                value=float(log.value) if log.value is not None else None,
                routine_progress=log.routine_progress,
                note=log.note,
            )
        )

    return [
        HabitSnapshot(
            id=h.id,
            name=h.name,
            description=h.description,
            direction=h.direction,
            status=h.status,
            start_date=h.start_date,
            end_date=h.end_date,
            archived_from=h.archived_from,
            schedule_versions=tuple(versions_by_habit[h.id]),
            pause_periods=tuple(pauses_by_habit[h.id]),
            logs=tuple(logs_by_habit[h.id]),
        )
        for h in habits
    ]


def ensure_achievements_seeded(db: Session) -> list[Achievement]:
    """Idempotently seed the 6 V1 participation milestones."""
    existing = {a.code: a for a in db.scalars(select(Achievement)).all()}
    inserted = False
    for spec in ACHIEVEMENT_SEED_DATA:
        if spec["code"] not in existing:
            db.add(
                Achievement(
                    code=spec["code"],
                    title=spec["title"],
                    description=spec["description"],
                    criteria_type=spec["criteria_type"],
                    threshold=spec["threshold"],
                )
            )
            inserted = True
    if inserted:
        db.commit()

    all_rows = list(db.scalars(select(Achievement)).all())
    all_rows.sort(key=lambda a: (_ACHIEVEMENT_ORDER.get(a.code, 999), a.title))
    return all_rows


def _gather_milestone_metrics(
    db: Session,
    user_id: uuid.UUID,
    today_local: date,
) -> MilestoneMetrics:
    mood_dates = list(
        db.scalars(select(MoodEntry.local_date).where(MoodEntry.user_id == user_id)).all()
    )
    journal_dates = list(
        db.scalars(
            select(JournalEntry.entry_date).where(JournalEntry.user_id == user_id)
        ).all()
    )
    exercise_dates = list(
        db.scalars(
            select(ExerciseLog.local_date).where(ExerciseLog.user_id == user_id)
        ).all()
    )
    breathing_count = (
        db.scalar(
            select(func.count())
            .select_from(ExerciseLog)
            .join(Exercise, ExerciseLog.exercise_id == Exercise.id)
            .where(
                ExerciseLog.user_id == user_id,
                Exercise.category == "breathing",
            )
        )
        or 0
    )

    habits = load_user_habit_snapshots(db, user_id)
    habit_completed_dates: list[date] = []
    challenge_completed_count = 0
    for h in habits:
        for log in h.logs:
            if log.completed:
                habit_completed_dates.append(log.log_date)
        stats = evaluate_habit_stats(h, today_local)
        if stats.challenge_completed:
            challenge_completed_count += 1

    active_date_set = (
        set(mood_dates) | set(journal_dates) | set(exercise_dates) | set(habit_completed_dates)
    )
    return MilestoneMetrics(
        mood_count=len(mood_dates),
        journal_count=len(journal_dates),
        habit_count=len(habits),
        active_days=len(active_date_set),
        breathing_count=breathing_count,
        challenge_completed_count=challenge_completed_count,
    )


def get_progress_summary(
    db: Session,
    user: User,
    *,
    range_type: Literal["week", "month"] = "week",
) -> ProgressSummaryResponse:
    """Compute weekly (7-day) or monthly (30-day) real-data progress summary."""
    _, today_local, _ = user_now_and_today(user.timezone)
    days_span = 7 if range_type == "week" else 30
    window_start = today_local - timedelta(days=days_span - 1)
    window_end = today_local

    mood_rows = list(
        db.execute(
            select(MoodEntry.local_date, MoodEntry.mood_level).where(
                MoodEntry.user_id == user.id,
                MoodEntry.local_date >= window_start,
                MoodEntry.local_date <= window_end,
            )
        ).all()
    )
    mood_dates = [r[0] for r in mood_rows]
    mood_levels = [r[1] for r in mood_rows]
    avg_mood = round(sum(mood_levels) / len(mood_levels), 2) if mood_levels else None

    journal_dates = list(
        db.scalars(
            select(JournalEntry.entry_date).where(
                JournalEntry.user_id == user.id,
                JournalEntry.entry_date >= window_start,
                JournalEntry.entry_date <= window_end,
            )
        ).all()
    )
    exercise_dates = list(
        db.scalars(
            select(ExerciseLog.local_date).where(
                ExerciseLog.user_id == user.id,
                ExerciseLog.local_date >= window_start,
                ExerciseLog.local_date <= window_end,
            )
        ).all()
    )

    habits = load_user_habit_snapshots(db, user.id)
    habit_completed_dates_in_window: list[date] = []
    habit_scheduled_days = 0
    habit_completed_on_scheduled = 0
    active_streaks_count = 0
    longest_streak_overall = 0

    for h in habits:
        full_stats = evaluate_habit_stats(h, today_local)
        longest_streak_overall = max(longest_streak_overall, full_stats.longest_streak)
        if h.status == "active" and full_stats.current_streak > 0:
            active_streaks_count += 1

        win_stats = evaluate_habit_stats(
            h,
            today_local,
            window_start=window_start,
            window_end=window_end,
        )
        habit_scheduled_days += win_stats.scheduled_count
        habit_completed_on_scheduled += win_stats.completed_count

        for log in h.logs:
            if log.completed and window_start <= log.log_date <= window_end:
                habit_completed_dates_in_window.append(log.log_date)

    active_date_set = (
        set(mood_dates)
        | set(journal_dates)
        | set(exercise_dates)
        | set(habit_completed_dates_in_window)
    )
    habit_rate = (
        round((habit_completed_on_scheduled / habit_scheduled_days) * 100.0, 1)
        if habit_scheduled_days > 0
        else None
    )

    return ProgressSummaryResponse(
        range=range_type,
        window_start=window_start,
        window_end=window_end,
        active_days=len(active_date_set),
        mood_count=len(mood_levels),
        average_mood=avg_mood,
        mood_distribution=build_mood_distribution(mood_levels),
        journal_count=len(journal_dates),
        exercise_sessions=len(exercise_dates),
        habit_completions=len(habit_completed_dates_in_window),
        habit_scheduled_days=habit_scheduled_days,
        habit_completion_rate=habit_rate,
        active_streaks_count=active_streaks_count,
        longest_streak_overall=longest_streak_overall,
    )


def get_mood_timeline(
    db: Session,
    user: User,
    *,
    days: int = 30,
) -> MoodTimelineResponse:
    """Return real-data daily mood timeline points and distribution."""
    _, today_local, _ = user_now_and_today(user.timezone)
    start_date = today_local - timedelta(days=days - 1)
    rows = list(
        db.execute(
            select(MoodEntry.local_date, MoodEntry.mood_level, MoodEntry.mood_label)
            .where(
                MoodEntry.user_id == user.id,
                MoodEntry.local_date >= start_date,
                MoodEntry.local_date <= today_local,
            )
            .order_by(MoodEntry.local_date.asc(), MoodEntry.recorded_at.asc())
        ).all()
    )
    return compute_mood_timeline_data(
        days=days,
        start_date=start_date,
        end_date=today_local,
        entries=[(r[0], r[1], r[2]) for r in rows],
    )


def get_activity_heatmap(
    db: Session,
    user: User,
    *,
    days: int = 90,
) -> HeatmapResponse:
    """Return activity heatmap including all preserved historical habit logs."""
    _, today_local, _ = user_now_and_today(user.timezone)
    start_date = today_local - timedelta(days=days - 1)

    mood_dates = list(
        db.scalars(
            select(MoodEntry.local_date).where(
                MoodEntry.user_id == user.id,
                MoodEntry.local_date >= start_date,
                MoodEntry.local_date <= today_local,
            )
        ).all()
    )
    journal_dates = list(
        db.scalars(
            select(JournalEntry.entry_date).where(
                JournalEntry.user_id == user.id,
                JournalEntry.entry_date >= start_date,
                JournalEntry.entry_date <= today_local,
            )
        ).all()
    )
    exercise_dates = list(
        db.scalars(
            select(ExerciseLog.local_date).where(
                ExerciseLog.user_id == user.id,
                ExerciseLog.local_date >= start_date,
                ExerciseLog.local_date <= today_local,
            )
        ).all()
    )
    habits = load_user_habit_snapshots(db, user.id)
    habit_completed_dates = [
        log.log_date
        for h in habits
        for log in h.logs
        if log.completed and start_date <= log.log_date <= today_local
    ]

    return compute_heatmap_data(
        start_date=start_date,
        end_date=today_local,
        mood_dates=mood_dates,
        journal_dates=journal_dates,
        habit_completed_dates=habit_completed_dates,
        exercise_dates=exercise_dates,
    )


def get_habits_progress(db: Session, user: User) -> ProgressHabitsResponse:
    """Return per-habit completion rates and streaks across active, ended, and archived habits."""
    _, today_local, _ = user_now_and_today(user.timezone)
    habits = load_user_habit_snapshots(db, user.id)

    items: list[HabitProgressItem] = []
    active_habits_count = 0
    longest_streak_overall = 0

    for h in habits:
        if h.status == "active":
            active_habits_count += 1
        stats = evaluate_habit_stats(h, today_local)
        longest_streak_overall = max(longest_streak_overall, stats.longest_streak)
        latest_version = (
            version_for_date(h.schedule_versions, min(today_local, habit_eval_end(h, today_local)))
            or (h.schedule_versions[-1] if h.schedule_versions else None)
        )
        items.append(
            HabitProgressItem(
                habit_id=h.id,
                name=h.name,
                direction=h.direction,
                status=h.status,
                tracking_type=latest_version.tracking_type if latest_version else "binary",
                schedule_type=latest_version.schedule_type if latest_version else "daily",
                start_date=h.start_date,
                end_date=h.end_date,
                archived_from=h.archived_from,
                current_streak=stats.current_streak,
                longest_streak=stats.longest_streak,
                completion_rate=stats.completion_rate,
                completed_count=stats.completed_count,
                scheduled_count=stats.scheduled_count,
                is_challenge=stats.is_challenge,
                challenge_completed=stats.challenge_completed,
            )
        )

    return ProgressHabitsResponse(
        items=items,
        active_habits_count=active_habits_count,
        longest_streak_overall=longest_streak_overall,
    )


def get_user_achievements(db: Session, user: User) -> AchievementsResponse:
    """Evaluate and return V1 non-judgmental participation milestones from real data."""
    utc_now, today_local, _ = user_now_and_today(user.timezone)
    catalog = ensure_achievements_seeded(db)
    metrics = _gather_milestone_metrics(db, user.id, today_local)
    rules = evaluate_milestone_rules(metrics)

    existing_unlocks = {
        ua.achievement_id: ua
        for ua in db.scalars(
            select(UserAchievement).where(UserAchievement.user_id == user.id)
        ).all()
    }

    changed = False
    for ach in catalog:
        _, qualified = rules.get(ach.code, (0, False))
        existing = existing_unlocks.get(ach.id)
        if qualified and existing is None:
            new_unlock = UserAchievement(
                user_id=user.id,
                achievement_id=ach.id,
                unlocked_at=utc_now,
            )
            db.add(new_unlock)
            existing_unlocks[ach.id] = new_unlock
            changed = True
        elif not qualified and existing is not None:
            db.delete(existing)
            existing_unlocks.pop(ach.id, None)
            changed = True

    if changed:
        db.commit()

    items: list[AchievementItem] = []
    unlocked_count = 0
    for ach in catalog:
        current_value, qualified = rules.get(ach.code, (0, False))
        unlock_row = existing_unlocks.get(ach.id)
        unlocked = bool(qualified and unlock_row is not None)
        if unlocked:
            unlocked_count += 1
        items.append(
            AchievementItem(
                code=ach.code,
                title=ach.title,
                description=ach.description,
                criteria_type=ach.criteria_type,
                threshold=ach.threshold,
                current_value=current_value,
                unlocked=unlocked,
                unlocked_at=unlock_row.unlocked_at if unlocked and unlock_row else None,
            )
        )

    return AchievementsResponse(
        unlocked_count=unlocked_count,
        total_count=len(items),
        items=items,
    )
