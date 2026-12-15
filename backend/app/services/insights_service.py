from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.wellness import ExerciseLog, JournalEntry, MoodEntry
from app.schemas.wellness import (
    InsightObservationSchema,
    InsightsSummaryResponse,
    MostConsistentHabitSchema,
)
from app.services.progress_service import (
    HabitSnapshot,
    evaluate_habit_stats,
    load_user_habit_snapshots,
)
from app.utils.time import user_now_and_today


def compute_weekly_insights(
    *,
    window_start: date,
    window_end: date,
    today_local: date,
    mood_entries: list[tuple[date, int]],
    journal_dates: list[date],
    exercise_dates: list[date],
    habits: list[HabitSnapshot],
) -> InsightsSummaryResponse:
    """Compute strictly factual, rule-based weekly observations from real stored records."""
    mood_levels = [level for _, level in mood_entries]
    mood_dates = [d for d, _ in mood_entries]
    mood_count = len(mood_levels)
    avg_mood = round(sum(mood_levels) / mood_count, 2) if mood_count > 0 else None

    habits_completed_count = 0
    habit_completed_dates: list[date] = []
    consistent_candidates: list[MostConsistentHabitSchema] = []

    for h in habits:
        completed_in_win = [
            log.log_date
            for log in h.logs
            if log.completed and window_start <= log.log_date <= window_end
        ]
        habits_completed_count += len(completed_in_win)
        habit_completed_dates.extend(completed_in_win)

        win_stats = evaluate_habit_stats(
            h,
            today_local,
            window_start=window_start,
            window_end=window_end,
        )
        if win_stats.scheduled_count > 0 and win_stats.completed_count > 0:
            consistent_candidates.append(
                MostConsistentHabitSchema(
                    habit_id=h.id,
                    name=h.name,
                    completed_count=win_stats.completed_count,
                    scheduled_count=win_stats.scheduled_count,
                    completion_rate=win_stats.completion_rate,
                )
            )

    most_consistent: MostConsistentHabitSchema | None = None
    if consistent_candidates:
        consistent_candidates.sort(
            key=lambda item: (-item.completion_rate, -item.completed_count, item.name.lower())
        )
        most_consistent = consistent_candidates[0]

    journal_count = len(journal_dates)
    exercise_count = len(exercise_dates)
    active_days_count = len(
        set(mood_dates) | set(journal_dates) | set(exercise_dates) | set(habit_completed_dates)
    )

    observations: list[InsightObservationSchema] = []
    if (
        mood_count == 0
        and habits_completed_count == 0
        and journal_count == 0
        and exercise_count == 0
    ):
        observations.append(
            InsightObservationSchema(
                key="empty_week",
                category="overview",
                text=(
                    "No check-ins recorded in the past 7 days yet. Log a mood, habit, "
                    "journal entry, or guided exercise to see your weekly summary."
                ),
            )
        )
    else:
        observations.append(
            InsightObservationSchema(
                key="active_days",
                category="overview",
                text=f"You recorded wellness activity on {active_days_count} of the last 7 days.",
            )
        )
        if mood_count > 0 and avg_mood is not None:
            entry_word = "check-in" if mood_count == 1 else "check-ins"
            observations.append(
                InsightObservationSchema(
                    key="mood_summary",
                    category="mood",
                    text=(
                        f"You logged {mood_count} mood {entry_word} this week with an "
                        f"average rating of {avg_mood}/5."
                    ),
                )
            )
        if habits_completed_count > 0:
            comp_word = "completion" if habits_completed_count == 1 else "completions"
            observations.append(
                InsightObservationSchema(
                    key="habit_completions",
                    category="habits",
                    text=(
                        f"You recorded {habits_completed_count} habit {comp_word} "
                        "over the past 7 days."
                    ),
                )
            )
        if most_consistent is not None:
            observations.append(
                InsightObservationSchema(
                    key="most_consistent_habit",
                    category="habits",
                    text=(
                        f"Your most consistent habit this week is {most_consistent.name} "
                        f"({most_consistent.completed_count}/{most_consistent.scheduled_count} "
                        f"scheduled days, {most_consistent.completion_rate}%)."
                    ),
                )
            )
        if journal_count > 0:
            j_word = "entry" if journal_count == 1 else "entries"
            observations.append(
                InsightObservationSchema(
                    key="journal_summary",
                    category="journal",
                    text=f"You wrote {journal_count} private journal {j_word} this week.",
                )
            )
        if exercise_count > 0:
            s_word = "session" if exercise_count == 1 else "sessions"
            observations.append(
                InsightObservationSchema(
                    key="exercise_summary",
                    category="exercises",
                    text=f"You completed {exercise_count} guided wellness {s_word} this week.",
                )
            )

    return InsightsSummaryResponse(
        window_start=window_start,
        window_end=window_end,
        mood_entries_count=mood_count,
        average_mood=avg_mood,
        habits_completed_count=habits_completed_count,
        journal_entries_count=journal_count,
        exercise_sessions_count=exercise_count,
        active_days_count=active_days_count,
        most_consistent_habit=most_consistent,
        observations=observations,
    )


def get_weekly_insights_summary(db: Session, user: User) -> InsightsSummaryResponse:
    """Load the user's past 7 days of stored records and compute rule-based insights."""
    _, today_local, _ = user_now_and_today(user.timezone)
    window_start = today_local - timedelta(days=6)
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

    return compute_weekly_insights(
        window_start=window_start,
        window_end=window_end,
        today_local=today_local,
        mood_entries=[(r[0], r[1]) for r in mood_rows],
        journal_dates=journal_dates,
        exercise_dates=exercise_dates,
        habits=habits,
    )
