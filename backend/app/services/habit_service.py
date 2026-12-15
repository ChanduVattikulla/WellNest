from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.habit import Habit, HabitLog, HabitPausePeriod, HabitScheduleVersion
from app.models.user import User
from app.schemas.habit import (
    ChallengeSummaryRead,
    HabitCalendarDayRead,
    HabitCreateRequest,
    HabitDetailRead,
    HabitListResponse,
    HabitLogRead,
    HabitLogUpsertRequest,
    HabitLogUpsertResponse,
    HabitPausePeriodRead,
    HabitRead,
    HabitScheduleVersionRead,
    HabitStatus,
    HabitUpdateRequest,
    WeeklyProgressRead,
    normalize_routine_steps_input,
    validate_schedule_and_tracking_fields,
)
from app.services.habit_engine import (
    build_calendar_history,
    compute_archive_effective_from,
    compute_habit_metrics,
    compute_pause_start_date,
    compute_resume_action,
    compute_schedule_edit_transition,
    evaluate_log_completion,
    get_current_open_schedule_version,
    get_schedule_version_for_date,
    get_today_local,
    is_paused_on,
    normalize_routine_progress,
)


def _load_habit_with_relations(
    db: Session,
    *,
    habit_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Habit:
    stmt = (
        select(Habit)
        .where(Habit.id == habit_id, Habit.user_id == user_id)
        .options(
            selectinload(Habit.schedule_versions),
            selectinload(Habit.pause_periods),
            selectinload(Habit.logs),
        )
    )
    habit = db.scalar(stmt)
    if habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found.")
    return habit


def _lock_owned_habit(
    db: Session,
    *,
    habit_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Habit:
    stmt = (
        select(Habit)
        .where(Habit.id == habit_id, Habit.user_id == user_id)
        .with_for_update()
    )
    habit = db.scalar(stmt)
    if habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found.")
    return habit


def _serialize_habit_read(
    habit: Habit,
    *,
    today_local: date,
    schedule_effective_from: date | None = None,
) -> HabitRead:
    versions = sorted(habit.schedule_versions, key=lambda v: v.effective_from)
    pauses = sorted(habit.pause_periods, key=lambda p: p.paused_from)
    logs = sorted(habit.logs, key=lambda entry: entry.log_date)

    current_version = get_current_open_schedule_version(versions)
    active_pause = next((p for p in pauses if p.paused_to is None), None)
    today_log = next((entry for entry in logs if entry.log_date == today_local), None)

    metrics = compute_habit_metrics(
        habit=habit,
        versions=versions,
        pause_periods=pauses,
        logs=logs,
        today_local=today_local,
        challenge_days=habit.challenge_days,
    )

    weekly_progress = (
        WeeklyProgressRead(
            week_start=metrics.weekly_progress.week_start,
            week_end=metrics.weekly_progress.week_end,
            completed_count=metrics.weekly_progress.completed_count,
            target_count=metrics.weekly_progress.target_count,
            remaining_count=metrics.weekly_progress.remaining_count,
            is_week_complete=metrics.weekly_progress.is_week_complete,
        )
        if metrics.weekly_progress is not None
        else None
    )

    challenge_summary = (
        ChallengeSummaryRead(
            is_challenge=metrics.challenge_summary.is_challenge,
            challenge_days=metrics.challenge_summary.challenge_days,
            start_date=metrics.challenge_summary.start_date,
            end_date=metrics.challenge_summary.end_date,
            completed_days=metrics.challenge_summary.completed_days,
            scheduled_days_total=metrics.challenge_summary.scheduled_days_total,
            scheduled_days_elapsed=metrics.challenge_summary.scheduled_days_elapsed,
            remaining_scheduled_days=metrics.challenge_summary.remaining_scheduled_days,
            completion_rate=metrics.challenge_summary.completion_rate,
            has_ended=metrics.challenge_summary.has_ended,
        )
        if metrics.challenge_summary is not None
        else None
    )

    return HabitRead(
        id=habit.id,
        name=habit.name,
        description=habit.description,
        direction=habit.direction,  # type: ignore[arg-type]
        status=habit.status,  # type: ignore[arg-type]
        start_date=habit.start_date,
        end_date=habit.end_date,
        archived_from=habit.archived_from,
        challenge_days=habit.challenge_days,
        created_at=habit.created_at,
        updated_at=habit.updated_at,
        current_schedule=HabitScheduleVersionRead.model_validate(current_version),
        active_pause=(
            HabitPausePeriodRead.model_validate(active_pause)
            if active_pause is not None
            else None
        ),
        today_log=HabitLogRead.model_validate(today_log) if today_log is not None else None,
        is_due_today=metrics.is_due_today,
        is_paused_today=metrics.is_paused_today,
        pause_starts_tomorrow=metrics.pause_starts_tomorrow,
        archived_starts_tomorrow=metrics.archived_starts_tomorrow,
        current_streak=metrics.current_streak,
        longest_streak=metrics.longest_streak,
        completion_rate=metrics.completion_rate,
        schedule_effective_from=schedule_effective_from,
        weekly_progress=weekly_progress,
        challenge_summary=challenge_summary,
    )


def list_habits(
    db: Session,
    *,
    user: User,
    status_filter: HabitStatus | None = None,
) -> HabitListResponse:
    """List habits owned by the user with computed today eligibility and streak metrics."""
    today_local = get_today_local(user.timezone)
    stmt = (
        select(Habit)
        .where(Habit.user_id == user.id)
        .options(
            selectinload(Habit.schedule_versions),
            selectinload(Habit.pause_periods),
            selectinload(Habit.logs),
        )
        .order_by(Habit.created_at.desc())
    )
    if status_filter is not None:
        stmt = stmt.where(Habit.status == status_filter)

    habits = db.scalars(stmt).all()
    items = [_serialize_habit_read(h, today_local=today_local) for h in habits]
    due_today_count = sum(1 for item in items if item.is_due_today)
    completed_today_count = sum(
        1
        for item in items
        if item.is_due_today and item.today_log is not None and item.today_log.completed
    )
    return HabitListResponse(
        items=items,
        today_local=today_local,
        due_today_count=due_today_count,
        completed_today_count=completed_today_count,
    )


def create_habit(db: Session, *, user: User, payload: HabitCreateRequest) -> HabitRead:
    """Create a habit and its initial schedule version starting on start_date."""
    today_local = get_today_local(user.timezone)
    start_date = payload.start_date or today_local
    end_date = payload.end_date
    if payload.challenge_days is not None:
        computed_end = start_date + timedelta(days=payload.challenge_days - 1)
        if end_date is not None and end_date != computed_end:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="end_date must match start_date + (challenge_days - 1) days.",
            )
        end_date = computed_end
    if end_date is not None and end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="end_date must be on or after start_date.",
        )

    habit = Habit(
        id=uuid.uuid4(),
        user_id=user.id,
        name=payload.name,
        description=payload.description,
        direction=payload.direction,
        status="active",
        start_date=start_date,
        end_date=end_date,
        archived_from=None,
        challenge_days=payload.challenge_days,
    )
    initial_version = HabitScheduleVersion(
        id=uuid.uuid4(),
        habit_id=habit.id,
        user_id=user.id,
        effective_from=start_date,
        effective_to=None,
        tracking_type=payload.tracking_type,
        target_value=payload.target_value,
        unit=payload.unit,
        routine_steps=payload.routine_steps,  # type: ignore[arg-type]
        schedule_type=payload.schedule_type,
        schedule_days=payload.schedule_days,
        weekly_target_count=payload.weekly_target_count,
    )
    db.add(habit)
    db.add(initial_version)
    db.commit()

    created = _load_habit_with_relations(db, habit_id=habit.id, user_id=user.id)
    return _serialize_habit_read(created, today_local=today_local)


def get_habit_detail(
    db: Session,
    *,
    user: User,
    habit_id: uuid.UUID,
) -> HabitDetailRead:
    """Fetch a single habit with full schedule versions, pause periods, logs, and calendar."""
    today_local = get_today_local(user.timezone)
    habit = _load_habit_with_relations(db, habit_id=habit_id, user_id=user.id)
    base = _serialize_habit_read(habit, today_local=today_local)
    raw_history = build_calendar_history(
        habit=habit,
        versions=habit.schedule_versions,
        pause_periods=habit.pause_periods,
        logs=habit.logs,
        today_local=today_local,
    )
    calendar_history = [
        HabitCalendarDayRead(
            date=entry["date"],
            scheduled=entry["scheduled"],
            paused=entry["paused"],
            completed=entry["completed"],
            partial=entry["partial"],
            log=HabitLogRead.model_validate(entry["log"]) if entry["log"] is not None else None,
        )
        for entry in raw_history
    ]
    return HabitDetailRead(
        **base.model_dump(),
        schedule_versions=[
            HabitScheduleVersionRead.model_validate(v)
            for v in sorted(habit.schedule_versions, key=lambda item: item.effective_from)
        ],
        pause_periods=[
            HabitPausePeriodRead.model_validate(p)
            for p in sorted(habit.pause_periods, key=lambda item: item.paused_from)
        ],
        logs=[
            HabitLogRead.model_validate(entry)
            for entry in sorted(habit.logs, key=lambda item: item.log_date, reverse=True)
        ],
        calendar_history=calendar_history,
    )


def update_habit(
    db: Session,
    *,
    user: User,
    habit_id: uuid.UUID,
    payload: HabitUpdateRequest,
) -> HabitRead:
    """Update habit metadata and/or apply versioned schedule transition rules."""
    today_local = get_today_local(user.timezone)
    habit = _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)
    if habit.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Archived habits cannot be modified.",
        )

    fields_set = payload.model_fields_set
    if "name" in fields_set:
        if payload.name is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Habit name cannot be null.",
            )
        habit.name = payload.name
    if "description" in fields_set:
        habit.description = payload.description

    if "challenge_days" in fields_set:
        habit.challenge_days = payload.challenge_days
        if payload.challenge_days is not None:
            computed_end = habit.start_date + timedelta(days=payload.challenge_days - 1)
            if "end_date" in fields_set and payload.end_date is not None:
                if payload.end_date != computed_end:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail="end_date must match start_date + (challenge_days - 1) days.",
                    )
            habit.end_date = computed_end
    if "end_date" in fields_set:
        if payload.end_date is not None and payload.end_date < habit.start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="end_date must be on or after start_date.",
            )
        habit.end_date = payload.end_date
        if payload.end_date is None and "challenge_days" not in fields_set:
            habit.challenge_days = None

    versions = db.scalars(
        select(HabitScheduleVersion)
        .where(HabitScheduleVersion.habit_id == habit.id)
        .order_by(HabitScheduleVersion.effective_from.asc())
    ).all()
    current_version = get_current_open_schedule_version(versions)
    assert isinstance(current_version, HabitScheduleVersion)

    new_tracking_type = (
        payload.tracking_type
        if "tracking_type" in fields_set and payload.tracking_type is not None
        else current_version.tracking_type
    )
    new_target_value = (
        payload.target_value
        if "target_value" in fields_set
        else current_version.target_value
    )
    new_unit = payload.unit if "unit" in fields_set else current_version.unit
    try:
        new_routine_steps = (
            normalize_routine_steps_input(payload.routine_steps)
            if "routine_steps" in fields_set
            else current_version.routine_steps
        )
        new_schedule_type = (
            payload.schedule_type
            if "schedule_type" in fields_set and payload.schedule_type is not None
            else current_version.schedule_type
        )
        new_schedule_days = (
            payload.schedule_days
            if "schedule_days" in fields_set and payload.schedule_days is not None
            else list(current_version.schedule_days or [])
        )
        new_weekly_target = (
            payload.weekly_target_count
            if "weekly_target_count" in fields_set
            else current_version.weekly_target_count
        )
        clean_target, clean_unit, clean_steps, clean_days, clean_weekly = (
            validate_schedule_and_tracking_fields(
                direction=habit.direction,  # type: ignore[arg-type]
                tracking_type=new_tracking_type,  # type: ignore[arg-type]
                target_value=new_target_value,
                unit=new_unit,
                routine_steps=new_routine_steps,
                schedule_type=new_schedule_type,  # type: ignore[arg-type]
                schedule_days=new_schedule_days,
                weekly_target_count=new_weekly_target,
            )
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    has_log_today = (
        db.scalar(
            select(HabitLog.id).where(
                HabitLog.habit_id == habit.id,
                HabitLog.log_date == today_local,
            )
        )
        is not None
    )

    decision = compute_schedule_edit_transition(
        habit_start_date=habit.start_date,
        current_version=current_version,
        new_tracking_type=new_tracking_type,
        new_target_value=clean_target,
        new_unit=clean_unit,
        new_routine_steps=clean_steps,
        new_schedule_type=new_schedule_type,
        new_schedule_days=clean_days,
        new_weekly_target_count=clean_weekly,
        today_local=today_local,
        has_log_today=has_log_today,
    )

    schedule_effective_from: date | None = None
    if decision.mode == "update_in_place":
        current_version.tracking_type = new_tracking_type
        current_version.target_value = clean_target
        current_version.unit = clean_unit
        current_version.routine_steps = clean_steps
        current_version.schedule_type = new_schedule_type
        current_version.schedule_days = clean_days
        current_version.weekly_target_count = clean_weekly
        schedule_effective_from = decision.effective_from
    elif decision.mode == "create_new_version":
        # Close open version and flush before inserting new open version to satisfy
        # partial unique index and GIST exclusion constraint statement-by-statement.
        current_version.effective_to = decision.close_previous_at
        db.flush()
        db.add(
            HabitScheduleVersion(
                id=uuid.uuid4(),
                habit_id=habit.id,
                user_id=user.id,
                effective_from=decision.effective_from,
                effective_to=None,
                tracking_type=new_tracking_type,
                target_value=clean_target,
                unit=clean_unit,
                routine_steps=clean_steps,
                schedule_type=new_schedule_type,
                schedule_days=clean_days,
                weekly_target_count=clean_weekly,
            )
        )
        schedule_effective_from = decision.effective_from

    db.commit()
    updated = _load_habit_with_relations(db, habit_id=habit.id, user_id=user.id)
    return _serialize_habit_read(
        updated,
        today_local=today_local,
        schedule_effective_from=schedule_effective_from,
    )


def delete_habit(db: Session, *, user: User, habit_id: uuid.UUID) -> None:
    """Permanently delete a user-owned habit and cascade child rows."""
    habit = _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)
    db.delete(habit)
    db.commit()


def pause_habit(db: Session, *, user: User, habit_id: uuid.UUID) -> HabitRead:
    """Pause an active habit; post-log pause begins tomorrow so today stays valid."""
    today_local = get_today_local(user.timezone)
    habit = _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)
    if habit.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only active habits can be paused.",
        )

    has_log_today = (
        db.scalar(
            select(HabitLog.id).where(
                HabitLog.habit_id == habit.id,
                HabitLog.log_date == today_local,
            )
        )
        is not None
    )
    paused_from = compute_pause_start_date(today_local, has_log_today)
    habit.status = "paused"
    db.add(
        HabitPausePeriod(
            id=uuid.uuid4(),
            habit_id=habit.id,
            user_id=user.id,
            paused_from=paused_from,
            paused_to=None,
        )
    )
    db.commit()

    refreshed = _load_habit_with_relations(db, habit_id=habit.id, user_id=user.id)
    return _serialize_habit_read(refreshed, today_local=today_local)


def resume_habit(db: Session, *, user: User, habit_id: uuid.UUID) -> HabitRead:
    """Resume a paused habit; deletes pending/zero-day pauses or closes at yesterday."""
    today_local = get_today_local(user.timezone)
    habit = _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)
    if habit.status != "paused":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only paused habits can be resumed.",
        )

    open_pause = db.scalar(
        select(HabitPausePeriod).where(
            HabitPausePeriod.habit_id == habit.id,
            HabitPausePeriod.paused_to.is_(None),
        )
    )
    if open_pause is not None:
        if compute_resume_action(open_pause.paused_from, today_local) == "delete":
            db.delete(open_pause)
        else:
            open_pause.paused_to = today_local - timedelta(days=1)

    habit.status = "active"
    db.commit()

    refreshed = _load_habit_with_relations(db, habit_id=habit.id, user_id=user.id)
    return _serialize_habit_read(refreshed, today_local=today_local)


def archive_habit(db: Session, *, user: User, habit_id: uuid.UUID) -> HabitRead:
    """Archive a habit; post-log archive takes effect tomorrow to preserve today's completion."""
    today_local = get_today_local(user.timezone)
    habit = _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)
    if habit.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Habit is already archived.",
        )

    has_log_today = (
        db.scalar(
            select(HabitLog.id).where(
                HabitLog.habit_id == habit.id,
                HabitLog.log_date == today_local,
            )
        )
        is not None
    )
    archived_from = max(
        habit.start_date,
        compute_archive_effective_from(today_local, has_log_today),
    )

    open_pause = db.scalar(
        select(HabitPausePeriod).where(
            HabitPausePeriod.habit_id == habit.id,
            HabitPausePeriod.paused_to.is_(None),
        )
    )
    if open_pause is not None:
        if open_pause.paused_from >= today_local:
            db.delete(open_pause)
        else:
            open_pause.paused_to = today_local - timedelta(days=1)

    habit.status = "archived"
    habit.archived_from = archived_from
    db.commit()

    refreshed = _load_habit_with_relations(db, habit_id=habit.id, user_id=user.id)
    return _serialize_habit_read(refreshed, today_local=today_local)


def upsert_habit_log(
    db: Session,
    *,
    user: User,
    habit_id: uuid.UUID,
    log_date: date,
    payload: HabitLogUpsertRequest,
) -> HabitLogUpsertResponse:
    """Create or update a daily habit log under strict date, pause, and version bounds."""
    today_local = get_today_local(user.timezone)
    habit = _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)

    if log_date > today_local:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Cannot log habit completions for future dates.",
        )
    if log_date < habit.start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Cannot log before habit start_date.",
        )
    if habit.end_date is not None and log_date > habit.end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Cannot log after habit end_date.",
        )
    if habit.archived_from is not None and log_date >= habit.archived_from:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Habit is archived on this date.",
        )

    pause_periods = db.scalars(
        select(HabitPausePeriod).where(HabitPausePeriod.habit_id == habit.id)
    ).all()
    if is_paused_on(pause_periods, log_date):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Habit is paused on this date.",
        )

    versions = db.scalars(
        select(HabitScheduleVersion)
        .where(HabitScheduleVersion.habit_id == habit.id)
        .order_by(HabitScheduleVersion.effective_from.asc())
    ).all()
    version = get_schedule_version_for_date(versions, log_date)
    if version is None or not isinstance(version, HabitScheduleVersion):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No active schedule version covers this log_date.",
        )

    clean_value = payload.value
    clean_routine_progress: dict[str, bool] | None = None

    if version.tracking_type in ("binary", "avoidance"):
        if payload.completed is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"completed is required for tracking_type='{version.tracking_type}'.",
            )
        clean_value = None
    elif version.tracking_type in ("quantity", "duration", "frequency"):
        if payload.value is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"value is required for tracking_type='{version.tracking_type}'.",
            )
    elif version.tracking_type == "routine":
        clean_value = None
        clean_routine_progress = normalize_routine_progress(
            version.routine_steps,
            payload.routine_progress,
        )

    completed = evaluate_log_completion(
        direction=habit.direction,
        tracking_type=version.tracking_type,
        target_value=version.target_value,
        routine_steps=version.routine_steps,
        completed=payload.completed,
        value=clean_value,
        routine_progress=clean_routine_progress,
    )

    existing_log = db.scalar(
        select(HabitLog).where(
            HabitLog.habit_id == habit.id,
            HabitLog.log_date == log_date,
        )
    )
    now_utc = datetime.now(UTC)
    if existing_log is not None:
        # Preserve immutable log_date and timezone_at_log on update.
        existing_log.schedule_version_id = version.id
        existing_log.completed = completed
        existing_log.value = clean_value
        existing_log.routine_progress = clean_routine_progress
        existing_log.note = payload.note
        existing_log.logged_at = now_utc
        log_record = existing_log
    else:
        log_record = HabitLog(
            id=uuid.uuid4(),
            habit_id=habit.id,
            user_id=user.id,
            schedule_version_id=version.id,
            log_date=log_date,
            completed=completed,
            value=clean_value,
            routine_progress=clean_routine_progress,
            note=payload.note,
            timezone_at_log=user.timezone,
            logged_at=now_utc,
        )
        db.add(log_record)

    db.commit()
    db.refresh(log_record)
    refreshed = _load_habit_with_relations(db, habit_id=habit.id, user_id=user.id)
    return HabitLogUpsertResponse(
        log=HabitLogRead.model_validate(log_record),
        habit=_serialize_habit_read(refreshed, today_local=today_local),
    )


def delete_habit_log(
    db: Session,
    *,
    user: User,
    habit_id: uuid.UUID,
    log_date: date,
) -> None:
    """Delete a daily habit log owned by the user."""
    _lock_owned_habit(db, habit_id=habit_id, user_id=user.id)
    existing_log = db.scalar(
        select(HabitLog).where(
            HabitLog.habit_id == habit_id,
            HabitLog.user_id == user.id,
            HabitLog.log_date == log_date,
        )
    )
    if existing_log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Habit log not found.",
        )
    db.delete(existing_log)
    db.commit()
