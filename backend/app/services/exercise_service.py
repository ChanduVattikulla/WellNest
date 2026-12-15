import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.user import User
from app.models.wellness import Exercise, ExerciseLog
from app.schemas.wellness import ExerciseLogCreate, ExerciseLogResponse
from app.services.progress_service import get_user_achievements
from app.utils.time import user_now_and_today

EXERCISE_SEED_DATA: tuple[dict[str, Any], ...] = (
    {
        "slug": "box-breathing",
        "title": "Box Breathing (4-4-4-4)",
        "category": "breathing",
        "description": (
            "A steady four-count breathing rhythm to help settle your pace and focus."
        ),
        "duration_seconds": 240,
        "instructions": [
            {
                "step": 1,
                "label": "Inhale",
                "text": "Breathe in gently through your nose for 4 seconds.",
                "duration_seconds": 4,
            },
            {
                "step": 2,
                "label": "Hold",
                "text": "Hold your breath comfortably for 4 seconds.",
                "duration_seconds": 4,
            },
            {
                "step": 3,
                "label": "Exhale",
                "text": "Breathe out smoothly for 4 seconds.",
                "duration_seconds": 4,
            },
            {
                "step": 4,
                "label": "Hold",
                "text": "Rest softly at the bottom of the breath for 4 seconds.",
                "duration_seconds": 4,
            },
        ],
        "is_active": True,
    },
    {
        "slug": "calm-breathing-4-7-8",
        "title": "4-7-8 Calm Breathing",
        "category": "breathing",
        "description": (
            "A paced breathing cadence with a longer exhale for quiet evening wind-down."
        ),
        "duration_seconds": 228,
        "instructions": [
            {
                "step": 1,
                "label": "Inhale",
                "text": "Inhale quietly through your nose for 4 seconds.",
                "duration_seconds": 4,
            },
            {
                "step": 2,
                "label": "Hold",
                "text": "Hold gently without strain for 7 seconds.",
                "duration_seconds": 7,
            },
            {
                "step": 3,
                "label": "Exhale",
                "text": "Exhale steadily through your mouth for 8 seconds.",
                "duration_seconds": 8,
            },
        ],
        "is_active": True,
    },
    {
        "slug": "grounding-5-4-3-2-1",
        "title": "5-4-3-2-1 Grounding",
        "category": "mindfulness",
        "description": (
            "A sensory awareness exercise that anchors attention to your immediate surroundings."
        ),
        "duration_seconds": 180,
        "instructions": [
            {
                "step": 1,
                "label": "See",
                "text": "Notice 5 distinct things in your surroundings.",
                "duration_seconds": 40,
            },
            {
                "step": 2,
                "label": "Feel",
                "text": "Notice 4 physical sensations, like feet on the floor or fabric.",
                "duration_seconds": 40,
            },
            {
                "step": 3,
                "label": "Hear",
                "text": "Listen for 3 background or nearby sounds.",
                "duration_seconds": 35,
            },
            {
                "step": 4,
                "label": "Smell",
                "text": "Notice 2 subtle scents in the air around you.",
                "duration_seconds": 35,
            },
            {
                "step": 5,
                "label": "Taste",
                "text": "Notice 1 taste or simply take one slow breath.",
                "duration_seconds": 30,
            },
        ],
        "is_active": True,
    },
    {
        "slug": "progressive-body-scan",
        "title": "Progressive Body Scan",
        "category": "relaxation",
        "description": (
            "A slow head-to-toe relaxation check-in to notice and release everyday tension."
        ),
        "duration_seconds": 300,
        "instructions": [
            {
                "step": 1,
                "label": "Face & Jaw",
                "text": "Soften your forehead, unclench your jaw, and drop your tongue.",
                "duration_seconds": 60,
            },
            {
                "step": 2,
                "label": "Shoulders & Arms",
                "text": "Let your shoulders drop away from your ears and relax your hands.",
                "duration_seconds": 60,
            },
            {
                "step": 3,
                "label": "Chest & Core",
                "text": "Notice your breath moving naturally without forcing it.",
                "duration_seconds": 60,
            },
            {
                "step": 4,
                "label": "Legs & Feet",
                "text": "Feel the weight of your legs and feet supported beneath you.",
                "duration_seconds": 60,
            },
            {
                "step": 5,
                "label": "Whole Body",
                "text": "Take three unhurried breaths before returning to your day.",
                "duration_seconds": 60,
            },
        ],
        "is_active": True,
    },
    {
        "slug": "mindful-check-in",
        "title": "Mindful Check-in",
        "category": "mindfulness",
        "description": (
            "A brief two-minute pause to observe thoughts and posture without judgment."
        ),
        "duration_seconds": 120,
        "instructions": [
            {
                "step": 1,
                "label": "Pause",
                "text": "Settle into a comfortable posture and soften your gaze.",
                "duration_seconds": 30,
            },
            {
                "step": 2,
                "label": "Breath",
                "text": "Follow three full inhales and exhales at your natural pace.",
                "duration_seconds": 30,
            },
            {
                "step": 3,
                "label": "Observe",
                "text": "Notice what is on your mind right now without trying to fix it.",
                "duration_seconds": 30,
            },
            {
                "step": 4,
                "label": "Intention",
                "text": "Choose one small, steady next step for the hour ahead.",
                "duration_seconds": 30,
            },
        ],
        "is_active": True,
    },
)

_SEED_ORDER: dict[str, int] = {
    item["slug"]: idx for idx, item in enumerate(EXERCISE_SEED_DATA)
}


def ensure_exercises_seeded(db: Session) -> list[Exercise]:
    """Idempotently seed the 5 non-medical V1 wellness exercises and return active catalog."""
    existing = {
        ex.slug: ex for ex in db.scalars(select(Exercise)).all()
    }
    inserted = False
    for spec in EXERCISE_SEED_DATA:
        if spec["slug"] not in existing:
            ex = Exercise(
                slug=spec["slug"],
                title=spec["title"],
                category=spec["category"],
                description=spec["description"],
                duration_seconds=spec["duration_seconds"],
                instructions=list(spec["instructions"]),
                is_active=spec["is_active"],
            )
            db.add(ex)
            inserted = True
    if inserted:
        db.commit()

    active = list(
        db.scalars(select(Exercise).where(Exercise.is_active.is_(True))).all()
    )
    active.sort(key=lambda ex: (_SEED_ORDER.get(ex.slug, 999), ex.title))
    return active


def list_active_exercises(db: Session) -> list[Exercise]:
    """Return active seeded wellness exercises in deterministic catalog order."""
    return ensure_exercises_seeded(db)


def log_exercise_completion(
    db: Session,
    user: User,
    exercise_id: uuid.UUID,
    payload: ExerciseLogCreate | None = None,
) -> ExerciseLog | None:
    """Record a completed exercise session anchored to user.timezone."""
    ensure_exercises_seeded(db)
    exercise = db.scalar(
        select(Exercise).where(
            Exercise.id == exercise_id,
            Exercise.is_active.is_(True),
        )
    )
    if exercise is None:
        return None

    utc_now, local_date, tz_name = user_now_and_today(user.timezone)
    duration = (
        payload.duration_seconds
        if payload is not None and payload.duration_seconds is not None
        else exercise.duration_seconds
    )
    log = ExerciseLog(
        user_id=user.id,
        exercise_id=exercise.id,
        completed_at=utc_now,
        local_date=local_date,
        timezone_at_entry=tz_name,
        duration_seconds=duration,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    log.exercise = exercise
    get_user_achievements(db, user)
    return log


def list_exercise_logs(
    db: Session,
    user_id: uuid.UUID,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[ExerciseLog], int]:
    """List exercise completion logs strictly owned by user_id."""
    conditions = [ExerciseLog.user_id == user_id]
    if start_date is not None:
        conditions.append(ExerciseLog.local_date >= start_date)
    if end_date is not None:
        conditions.append(ExerciseLog.local_date <= end_date)

    total = db.scalar(select(func.count()).select_from(ExerciseLog).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(ExerciseLog)
            .options(joinedload(ExerciseLog.exercise))
            .where(*conditions)
            .order_by(ExerciseLog.completed_at.desc(), ExerciseLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def serialize_exercise_log(log: ExerciseLog) -> ExerciseLogResponse:
    """Serialize an ExerciseLog ORM row including parent exercise metadata."""
    return ExerciseLogResponse(
        id=log.id,
        exercise_id=log.exercise_id,
        exercise_slug=log.exercise.slug,
        exercise_title=log.exercise.title,
        exercise_category=log.exercise.category,
        completed_at=log.completed_at,
        local_date=log.local_date,
        timezone_at_entry=log.timezone_at_entry,
        duration_seconds=log.duration_seconds,
        created_at=log.created_at,
    )
