from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.wellness import Exercise, ExerciseLog, JournalEntry, MoodEntry
from app.schemas.wellness import (
    DashboardDailyProgress,
    DashboardHabitItem,
    DashboardHabitLogSchema,
    DashboardInsightPreview,
    DashboardJournalPreview,
    DashboardTodayResponse,
    ExerciseResponse,
    MoodEntryResponse,
)
from app.services.exercise_service import ensure_exercises_seeded
from app.services.insights_service import get_weekly_insights_summary
from app.services.progress_service import (
    evaluate_habit_stats,
    is_paused_on,
    is_scheduled_on,
    load_user_habit_snapshots,
    version_for_date,
)
from app.utils.time import user_now_and_today


def _make_journal_excerpt(content: str, max_len: int = 140) -> str:
    collapsed = " ".join(content.split())
    if len(collapsed) <= max_len:
        return collapsed
    return collapsed[: max_len - 3].rstrip() + "..."


def _pick_suggested_exercise(
    exercises: list[Exercise],
    completed_today_ids: set,
    day_ordinal: int,
) -> ExerciseResponse | None:
    if not exercises:
        return None
    remaining = [ex for ex in exercises if ex.id not in completed_today_ids]
    pool = remaining if remaining else exercises
    chosen = pool[day_ordinal % len(pool)]
    return ExerciseResponse.model_validate(chosen)


def get_dashboard_today(db: Session, user: User) -> DashboardTodayResponse:
    """Aggregate today's moods, eligible habits, journal preview, exercise, and weekly insight."""
    _, today_local, tz_name = user_now_and_today(user.timezone)

    today_mood_rows = list(
        db.scalars(
            select(MoodEntry)
            .where(
                MoodEntry.user_id == user.id,
                MoodEntry.local_date == today_local,
            )
            .order_by(MoodEntry.recorded_at.desc(), MoodEntry.created_at.desc())
        ).all()
    )
    today_moods = [MoodEntryResponse.model_validate(m) for m in today_mood_rows]
    latest_mood = today_moods[0] if today_moods else None

    journals_today_count = (
        db.scalar(
            select(func.count())
            .select_from(JournalEntry)
            .where(
                JournalEntry.user_id == user.id,
                JournalEntry.entry_date == today_local,
            )
        )
        or 0
    )
    latest_journal_row = db.scalar(
        select(JournalEntry)
        .where(JournalEntry.user_id == user.id)
        .order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc())
        .limit(1)
    )
    latest_journal = (
        DashboardJournalPreview(
            id=latest_journal_row.id,
            title=latest_journal_row.title,
            excerpt=_make_journal_excerpt(latest_journal_row.content),
            entry_date=latest_journal_row.entry_date,
            tags=list(latest_journal_row.tags),
            updated_at=latest_journal_row.updated_at,
        )
        if latest_journal_row is not None
        else None
    )

    today_exercise_ids = list(
        db.scalars(
            select(ExerciseLog.exercise_id).where(
                ExerciseLog.user_id == user.id,
                ExerciseLog.local_date == today_local,
            )
        ).all()
    )
    exercises = ensure_exercises_seeded(db)
    suggested_exercise = _pick_suggested_exercise(
        exercises,
        set(today_exercise_ids),
        today_local.toordinal(),
    )

    # Evaluate today's eligible habits per architecture.md §5.6 date-boundary rules
    habits = load_user_habit_snapshots(db, user.id)
    today_habits: list[DashboardHabitItem] = []
    habits_completed_today = 0

    for h in habits:
        if h.start_date > today_local:
            continue
        if h.end_date is not None and today_local > h.end_date:
            continue
        if h.archived_from is not None and today_local >= h.archived_from:
            continue
        if is_paused_on(h.pause_periods, today_local):
            continue

        version = version_for_date(h.schedule_versions, today_local)
        if version is None:
            continue
        today_log = next((log for log in h.logs if log.log_date == today_local), None)
        scheduled_today = version.schedule_type == "weekly_target" or is_scheduled_on(
            version, today_local
        )
        if not scheduled_today and today_log is None:
            continue

        stats = evaluate_habit_stats(h, today_local)
        if today_log is not None and today_log.completed:
            habits_completed_today += 1

        today_habits.append(
            DashboardHabitItem(
                habit_id=h.id,
                name=h.name,
                description=h.description,
                direction=h.direction,
                status=h.status,
                tracking_type=version.tracking_type,
                target_value=version.target_value,
                unit=version.unit,
                routine_steps=version.routine_steps,
                schedule_type=version.schedule_type,
                current_streak=stats.current_streak,
                pause_starts_tomorrow=(
                    h.status == "paused" and not is_paused_on(h.pause_periods, today_local)
                ),
                archive_starts_tomorrow=(
                    h.status == "archived"
                    and h.archived_from is not None
                    and today_local < h.archived_from
                ),
                today_log=(
                    DashboardHabitLogSchema(
                        log_date=today_log.log_date,
                        completed=today_log.completed,
                        value=today_log.value,
                        routine_progress=today_log.routine_progress,
                        note=today_log.note,
                    )
                    if today_log is not None
                    else None
                ),
            )
        )

    habits_total_today = len(today_habits)
    completion_pct = (
        round((habits_completed_today / habits_total_today) * 100.0, 1)
        if habits_total_today > 0
        else 0.0
    )

    weekly_insights = get_weekly_insights_summary(db, user)
    headline = (
        weekly_insights.observations[0].text
        if weekly_insights.observations
        else "Your weekly summary updates automatically as you check in."
    )
    insight_preview = DashboardInsightPreview(
        window_start=weekly_insights.window_start,
        window_end=weekly_insights.window_end,
        mood_entries_count=weekly_insights.mood_entries_count,
        habits_completed_count=weekly_insights.habits_completed_count,
        average_mood=weekly_insights.average_mood,
        most_consistent_habit_name=(
            weekly_insights.most_consistent_habit.name
            if weekly_insights.most_consistent_habit
            else None
        ),
        headline=headline,
    )

    return DashboardTodayResponse(
        today_local=today_local,
        timezone=tz_name,
        greeting_name=user.display_name,
        today_moods=today_moods,
        latest_mood=latest_mood,
        today_habits=today_habits,
        daily_progress=DashboardDailyProgress(
            habits_completed_today=habits_completed_today,
            habits_total_today=habits_total_today,
            completion_percentage=completion_pct,
            moods_logged_today=len(today_moods),
            journals_written_today=journals_today_count,
            exercises_completed_today=len(today_exercise_ids),
        ),
        latest_journal=latest_journal,
        suggested_exercise=suggested_exercise,
        weekly_insight_preview=insight_preview,
    )
