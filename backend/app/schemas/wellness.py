import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MOOD_LABELS: dict[int, str] = {
    1: "Very Low",
    2: "Low",
    3: "Neutral",
    4: "Good",
    5: "Great",
}

DEFAULT_MOOD_TAGS: tuple[str, ...] = (
    "Calm",
    "Focused",
    "Tired",
    "Stressed",
    "Energized",
    "Grateful",
)


def _normalize_tags(raw_tags: list[str]) -> list[str]:
    """Strip, bound length, and deduplicate tags while preserving order."""
    seen: set[str] = set()
    normalized: list[str] = []
    for item in raw_tags:
        cleaned = item.strip()
        if not cleaned:
            continue
        if len(cleaned) > 32:
            raise ValueError("Each tag must be at most 32 characters.")
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(cleaned)
    return normalized


# ---------------------------------------------------------------------------
# Mood schemas
# ---------------------------------------------------------------------------


class MoodEntryCreate(BaseModel):
    """Payload to record a new 5-point neutral mood entry."""

    model_config = ConfigDict(extra="forbid")

    mood_level: int = Field(ge=1, le=5)
    mood_label: str | None = Field(default=None, max_length=32)
    tags: list[str] = Field(default_factory=list, max_length=10)
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("mood_label")
    @classmethod
    def validate_mood_label(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        return _normalize_tags(value)

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class MoodEntryUpdate(BaseModel):
    """Payload to edit an existing mood entry without changing immutable dates."""

    model_config = ConfigDict(extra="forbid")

    mood_level: int | None = Field(default=None, ge=1, le=5)
    mood_label: str | None = Field(default=None, max_length=32)
    tags: list[str] | None = Field(default=None, max_length=10)
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("mood_label")
    @classmethod
    def validate_mood_label(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return _normalize_tags(value)

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class MoodEntryResponse(BaseModel):
    """Serialized mood check-in record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mood_level: int
    mood_label: str
    tags: list[str]
    note: str | None
    recorded_at: datetime
    local_date: date
    timezone_at_entry: str
    created_at: datetime
    updated_at: datetime


class MoodListResponse(BaseModel):
    """Paginated list of mood entries."""

    items: list[MoodEntryResponse]
    total: int


# ---------------------------------------------------------------------------
# Journal schemas
# ---------------------------------------------------------------------------


class JournalEntryCreate(BaseModel):
    """Payload to create a private journal entry."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    tags: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Journal content cannot be empty.")
        return cleaned

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        return _normalize_tags(value)


class JournalEntryUpdate(BaseModel):
    """Payload to update a journal entry without altering immutable entry_date."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=20000)
    tags: list[str] | None = Field(default=None, max_length=10)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Journal content cannot be empty.")
        return cleaned

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return _normalize_tags(value)


class JournalEntryResponse(BaseModel):
    """Serialized private journal entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    content: str
    tags: list[str]
    entry_date: date
    timezone_at_entry: str
    created_at: datetime
    updated_at: datetime


class JournalListResponse(BaseModel):
    """Paginated list of journal entries."""

    items: list[JournalEntryResponse]
    total: int


# ---------------------------------------------------------------------------
# Exercise & toolkit schemas
# ---------------------------------------------------------------------------


class ExerciseStepSchema(BaseModel):
    """Single guided step in a non-medical wellness exercise."""

    step: int
    label: str
    text: str
    duration_seconds: int | None = None


class ExerciseResponse(BaseModel):
    """Serialized wellness toolkit exercise."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    category: Literal["breathing", "mindfulness", "relaxation"]
    description: str
    duration_seconds: int
    instructions: list[ExerciseStepSchema]
    is_active: bool


class ExerciseListResponse(BaseModel):
    """Catalog of active non-medical wellness exercises."""

    items: list[ExerciseResponse]


class ExerciseLogCreate(BaseModel):
    """Optional payload when logging a completed wellness exercise."""

    model_config = ConfigDict(extra="forbid")

    duration_seconds: int | None = Field(default=None, gt=0, le=7200)


class ExerciseLogResponse(BaseModel):
    """Serialized completed exercise session log."""

    id: uuid.UUID
    exercise_id: uuid.UUID
    exercise_slug: str
    exercise_title: str
    exercise_category: str
    completed_at: datetime
    local_date: date
    timezone_at_entry: str
    duration_seconds: int
    created_at: datetime


class ExerciseLogListResponse(BaseModel):
    """Paginated list of exercise completion logs."""

    items: list[ExerciseLogResponse]
    total: int


# ---------------------------------------------------------------------------
# Progress & milestone schemas
# ---------------------------------------------------------------------------


class MoodDistributionItem(BaseModel):
    """Count of mood entries per level (1..5)."""

    mood_level: int
    mood_label: str
    count: int


class ProgressSummaryResponse(BaseModel):
    """Weekly or monthly real-data progress summary."""

    range: Literal["week", "month"]
    window_start: date
    window_end: date
    active_days: int
    mood_count: int
    average_mood: float | None
    mood_distribution: list[MoodDistributionItem]
    journal_count: int
    exercise_sessions: int
    habit_completions: int
    habit_scheduled_days: int
    habit_completion_rate: float | None
    active_streaks_count: int
    longest_streak_overall: int


class MoodTimelinePoint(BaseModel):
    """Daily aggregated mood data point."""

    date: date
    average_mood: float
    entry_count: int
    min_mood: int
    max_mood: int
    latest_label: str


class MoodTimelineResponse(BaseModel):
    """Mood timeline series and distribution over real stored entries."""

    days: int
    start_date: date
    end_date: date
    total_entries: int
    overall_average: float | None
    points: list[MoodTimelinePoint]
    distribution: list[MoodDistributionItem]


class HeatmapDayItem(BaseModel):
    """Activity breakdown for a single calendar date."""

    date: date
    mood_count: int
    journal_count: int
    habit_completions: int
    exercise_count: int
    total_count: int
    intensity: int


class HeatmapResponse(BaseModel):
    """Multi-day activity heatmap including historical archived/ended habit logs."""

    days: int
    start_date: date
    end_date: date
    active_days: int
    total_activities: int
    items: list[HeatmapDayItem]


class HabitProgressItem(BaseModel):
    """Progress summary for an individual habit over its evaluation span."""

    habit_id: uuid.UUID
    name: str
    direction: str
    status: str
    tracking_type: str
    schedule_type: str
    start_date: date
    end_date: date | None
    archived_from: date | None
    current_streak: int
    longest_streak: int
    completion_rate: float
    completed_count: int
    scheduled_count: int
    is_challenge: bool
    challenge_completed: bool


class ProgressHabitsResponse(BaseModel):
    """Habit completion rates and streak summary across all user habits."""

    items: list[HabitProgressItem]
    active_habits_count: int
    longest_streak_overall: int


class AchievementItem(BaseModel):
    """Non-judgmental participation milestone with real-data progress."""

    code: str
    title: str
    description: str
    criteria_type: str
    threshold: int
    current_value: int
    unlocked: bool
    unlocked_at: datetime | None


class AchievementsResponse(BaseModel):
    """All V1 participation milestones and user unlock state."""

    unlocked_count: int
    total_count: int
    items: list[AchievementItem]


# ---------------------------------------------------------------------------
# Rule-based insights schemas
# ---------------------------------------------------------------------------


class MostConsistentHabitSchema(BaseModel):
    """Most consistently completed habit in the weekly insight window."""

    habit_id: uuid.UUID
    name: str
    completed_count: int
    scheduled_count: int
    completion_rate: float


class InsightObservationSchema(BaseModel):
    """Single factual, rule-based weekly observation."""

    key: str
    category: Literal["overview", "mood", "habits", "journal", "exercises"]
    text: str


class InsightsSummaryResponse(BaseModel):
    """Rule-based weekly activity observations computed strictly from stored data."""

    window_start: date
    window_end: date
    mood_entries_count: int
    average_mood: float | None
    habits_completed_count: int
    journal_entries_count: int
    exercise_sessions_count: int
    active_days_count: int
    most_consistent_habit: MostConsistentHabitSchema | None
    observations: list[InsightObservationSchema]


# ---------------------------------------------------------------------------
# Dashboard schemas
# ---------------------------------------------------------------------------


class DashboardHabitLogSchema(BaseModel):
    """Today's habit log summary for dashboard checklist items."""

    log_date: date
    completed: bool
    value: float | None
    routine_progress: dict[str, Any] | list[Any] | None
    note: str | None


class DashboardHabitItem(BaseModel):
    """Single eligible habit item for Today's Dashboard checklist."""

    habit_id: uuid.UUID
    name: str
    description: str | None
    direction: str
    status: str
    tracking_type: str
    target_value: float | None
    unit: str | None
    routine_steps: list[Any] | None
    schedule_type: str
    current_streak: int
    pause_starts_tomorrow: bool
    archive_starts_tomorrow: bool
    today_log: DashboardHabitLogSchema | None


class DashboardDailyProgress(BaseModel):
    """Today's daily completion overview."""

    habits_completed_today: int
    habits_total_today: int
    completion_percentage: float
    moods_logged_today: int
    journals_written_today: int
    exercises_completed_today: int


class DashboardJournalPreview(BaseModel):
    """Short preview of the user's latest private journal entry."""

    id: uuid.UUID
    title: str | None
    excerpt: str
    entry_date: date
    tags: list[str]
    updated_at: datetime


class DashboardInsightPreview(BaseModel):
    """Compact weekly insight summary for the home dashboard."""

    window_start: date
    window_end: date
    mood_entries_count: int
    habits_completed_count: int
    average_mood: float | None
    most_consistent_habit_name: str | None
    headline: str


class DashboardTodayResponse(BaseModel):
    """Aggregated Home Dashboard payload anchored to user.timezone."""

    today_local: date
    timezone: str
    greeting_name: str
    today_moods: list[MoodEntryResponse]
    latest_mood: MoodEntryResponse | None
    today_habits: list[DashboardHabitItem]
    daily_progress: DashboardDailyProgress
    latest_journal: DashboardJournalPreview | None
    suggested_exercise: ExerciseResponse | None
    weekly_insight_preview: DashboardInsightPreview
