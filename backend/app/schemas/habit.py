import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

HabitDirection = Literal["build", "reduce"]
HabitStatus = Literal["active", "paused", "archived"]
TrackingType = Literal["binary", "quantity", "duration", "frequency", "avoidance", "routine"]
ScheduleType = Literal["daily", "weekdays", "custom_weekly", "weekly_target"]


class RoutineStepSchema(BaseModel):
    """Single step inside a routine/checklist habit."""

    id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=120)
    required: bool = True

    @field_validator("id", "title")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Must not be blank.")
        return stripped


class RoutineStepCreateInput(BaseModel):
    """Input representation for creating/updating a routine step."""

    id: str | None = Field(default=None, max_length=64)
    title: str = Field(..., min_length=1, max_length=120)
    required: bool = True

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Routine step title must not be blank.")
        return stripped


def normalize_routine_steps_input(
    steps: list[RoutineStepCreateInput | RoutineStepSchema | dict[str, Any] | str] | None,
) -> list[dict[str, Any]] | None:
    """Normalize routine step inputs into canonical {id, title, required} dicts."""
    if steps is None:
        return None

    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, raw_step in enumerate(steps):
        if isinstance(raw_step, str):
            title = raw_step.strip()
            if not title:
                raise ValueError("Routine step title must not be blank.")
            step_id = f"step_{idx + 1}"
            required = True
        elif isinstance(raw_step, (RoutineStepCreateInput, RoutineStepSchema)):
            title = raw_step.title.strip()
            step_id = (raw_step.id or f"step_{idx + 1}").strip()
            required = raw_step.required
        elif isinstance(raw_step, dict):
            title = str(raw_step.get("title", "")).strip()
            if not title:
                raise ValueError("Routine step title must not be blank.")
            raw_id = raw_step.get("id")
            step_id = str(raw_id).strip() if raw_id else f"step_{idx + 1}"
            required = bool(raw_step.get("required", True))
        else:
            raise ValueError("Invalid routine step entry.")

        if not step_id:
            step_id = f"step_{idx + 1}"
        if step_id in seen_ids:
            raise ValueError(f"Duplicate routine step id '{step_id}'.")
        seen_ids.add(step_id)
        normalized.append({"id": step_id, "title": title, "required": required})
    return normalized


def validate_schedule_and_tracking_fields(
    *,
    direction: HabitDirection,
    tracking_type: TrackingType,
    target_value: Decimal | None,
    unit: str | None,
    routine_steps: list[dict[str, Any]] | None,
    schedule_type: ScheduleType,
    schedule_days: list[int] | None,
    weekly_target_count: int | None,
) -> tuple[Decimal | None, str | None, list[dict[str, Any]] | None, list[int], int | None]:
    """Validate and normalize tracking + schedule fields consistently across create/update."""
    clean_unit = unit.strip() if unit is not None else None
    if clean_unit == "":
        clean_unit = None

    if tracking_type in ("quantity", "duration", "frequency"):
        if target_value is None:
            raise ValueError(f"target_value is required for tracking_type='{tracking_type}'.")
        if direction == "build" and target_value <= 0:
            raise ValueError("target_value must be greater than 0 for build habits.")
        if direction == "reduce" and target_value < 0:
            raise ValueError("target_value must be 0 or greater for reduce habits.")
        clean_target = target_value
        clean_steps = None
    elif tracking_type == "routine":
        if not routine_steps:
            raise ValueError("routine_steps must contain at least one step for routine habits.")
        if not any(bool(step.get("required", True)) for step in routine_steps):
            raise ValueError("routine_steps must include at least one required step.")
        clean_target = None
        clean_unit = None
        clean_steps = routine_steps
    else:
        # binary | avoidance
        clean_target = None
        clean_unit = None
        clean_steps = None

    raw_days = schedule_days or []
    for day in raw_days:
        if not isinstance(day, int) or isinstance(day, bool) or day < 0 or day > 6:
            raise ValueError("schedule_days entries must be integers from 0 (Mon) to 6 (Sun).")

    if schedule_type == "custom_weekly":
        clean_days = sorted(set(raw_days))
        if not clean_days:
            raise ValueError("schedule_days must be non-empty when schedule_type='custom_weekly'.")
        clean_weekly_count = None
    elif schedule_type == "weekly_target":
        if weekly_target_count is None or weekly_target_count < 1 or weekly_target_count > 7:
            raise ValueError(
                "weekly_target_count must be between 1 and 7 when schedule_type='weekly_target'."
            )
        clean_days = []
        clean_weekly_count = weekly_target_count
    else:
        # daily | weekdays
        clean_days = []
        clean_weekly_count = None

    return clean_target, clean_unit, clean_steps, clean_days, clean_weekly_count


class HabitCreateRequest(BaseModel):
    """Payload to create a custom habit with its initial schedule version."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    direction: HabitDirection = "build"
    start_date: date | None = None
    end_date: date | None = None
    challenge_days: int | None = Field(default=None, ge=1, le=3650)

    tracking_type: TrackingType = "binary"
    target_value: Decimal | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=40)
    routine_steps: list[RoutineStepCreateInput | str] | None = Field(default=None, max_length=30)

    schedule_type: ScheduleType = "daily"
    schedule_days: list[int] = Field(default_factory=list)
    weekly_target_count: int | None = Field(default=None, ge=1, le=7)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Habit name must not be blank.")
        return stripped

    @field_validator("description")
    @classmethod
    def _strip_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @model_validator(mode="after")
    def _validate_habit_create(self) -> "HabitCreateRequest":
        normalized_steps = normalize_routine_steps_input(self.routine_steps)
        target, unit, steps, days, weekly_count = validate_schedule_and_tracking_fields(
            direction=self.direction,
            tracking_type=self.tracking_type,
            target_value=self.target_value,
            unit=self.unit,
            routine_steps=normalized_steps,
            schedule_type=self.schedule_type,
            schedule_days=self.schedule_days,
            weekly_target_count=self.weekly_target_count,
        )
        self.target_value = target
        self.unit = unit
        self.routine_steps = steps  # type: ignore[assignment]
        self.schedule_days = days
        self.weekly_target_count = weekly_count

        if self.start_date is not None and self.end_date is not None:
            if self.end_date < self.start_date:
                raise ValueError("end_date must be on or after start_date.")
            if self.challenge_days is not None:
                expected_end = self.start_date + timedelta(days=self.challenge_days - 1)
                if self.end_date != expected_end:
                    raise ValueError(
                        "end_date must equal start_date + (challenge_days - 1) days "
                        "when both are provided."
                    )
        return self


class HabitUpdateRequest(BaseModel):
    """Payload to update habit metadata and/or schedule/tracking configuration."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    end_date: date | None = None
    challenge_days: int | None = Field(default=None, ge=1, le=3650)

    tracking_type: TrackingType | None = None
    target_value: Decimal | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=40)
    routine_steps: list[RoutineStepCreateInput | str] | None = Field(default=None, max_length=30)

    schedule_type: ScheduleType | None = None
    schedule_days: list[int] | None = None
    weekly_target_count: int | None = Field(default=None, ge=1, le=7)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Habit name must not be blank.")
        return stripped

    @field_validator("description")
    @classmethod
    def _strip_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class HabitLogUpsertRequest(BaseModel):
    """Payload for creating or updating a habit log for a specific local calendar date."""

    model_config = ConfigDict(extra="forbid")

    completed: bool | None = None
    value: Decimal | None = Field(default=None, ge=0)
    routine_progress: dict[str, bool] | list[str] | list[bool] | None = None
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note")
    @classmethod
    def _strip_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class HabitScheduleVersionRead(BaseModel):
    """Serialized schedule/tracking version for a habit."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    habit_id: uuid.UUID
    effective_from: date
    effective_to: date | None
    tracking_type: TrackingType
    target_value: Decimal | None
    unit: str | None
    routine_steps: list[RoutineStepSchema] | None
    schedule_type: ScheduleType
    schedule_days: list[int]
    weekly_target_count: int | None
    created_at: datetime


class HabitPausePeriodRead(BaseModel):
    """Serialized pause interval for a habit."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    habit_id: uuid.UUID
    paused_from: date
    paused_to: date | None
    created_at: datetime


class HabitLogRead(BaseModel):
    """Serialized daily habit log."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    habit_id: uuid.UUID
    schedule_version_id: uuid.UUID
    log_date: date
    completed: bool
    value: Decimal | None
    routine_progress: dict[str, bool] | None
    note: str | None
    timezone_at_log: str
    logged_at: datetime
    created_at: datetime
    updated_at: datetime


class ChallengeSummaryRead(BaseModel):
    """Progress summary for a time-limited challenge or ended habit."""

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


class WeeklyProgressRead(BaseModel):
    """Current ISO week progress for weekly_target habits."""

    week_start: date
    week_end: date
    completed_count: int
    target_count: int
    remaining_count: int
    is_week_complete: bool


class HabitRead(BaseModel):
    """Habit summary and computed today/streak status."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    direction: HabitDirection
    status: HabitStatus
    start_date: date
    end_date: date | None
    archived_from: date | None
    challenge_days: int | None
    created_at: datetime
    updated_at: datetime

    current_schedule: HabitScheduleVersionRead
    active_pause: HabitPausePeriodRead | None = None
    today_log: HabitLogRead | None = None

    is_due_today: bool
    is_paused_today: bool
    pause_starts_tomorrow: bool
    archived_starts_tomorrow: bool
    current_streak: int
    longest_streak: int
    completion_rate: float
    schedule_effective_from: date | None = None
    weekly_progress: WeeklyProgressRead | None = None
    challenge_summary: ChallengeSummaryRead | None = None


class HabitListResponse(BaseModel):
    """List of user habits with today summary metrics."""

    items: list[HabitRead]
    today_local: date
    due_today_count: int
    completed_today_count: int


class HabitCalendarDayRead(BaseModel):
    """Single day entry for habit calendar history."""

    date: date
    scheduled: bool
    paused: bool
    completed: bool
    partial: bool
    log: HabitLogRead | None = None


class HabitDetailRead(HabitRead):
    """Detailed habit response including schedule history, pauses, logs, and calendar."""

    schedule_versions: list[HabitScheduleVersionRead]
    pause_periods: list[HabitPausePeriodRead]
    logs: list[HabitLogRead]
    calendar_history: list[HabitCalendarDayRead]


class HabitLogUpsertResponse(BaseModel):
    """Response returned after logging or updating a habit log."""

    log: HabitLogRead
    habit: HabitRead
