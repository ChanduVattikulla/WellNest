import pytest
from fastapi import HTTPException

from app.core.features import (
    FEATURE_REGISTRY,
    FEATURES_BY_KEY,
    is_feature_enabled,
    require_feature,
)


def test_feature_registry_has_unique_keys_and_valid_states() -> None:
    keys = [f.key for f in FEATURE_REGISTRY]
    assert len(keys) == len(set(keys))
    assert set(FEATURES_BY_KEY.keys()) == set(keys)


def test_coming_soon_and_planned_features_are_disabled() -> None:
    for key in (
        "ai_insights",
        "sentiment_analysis",
        "ai_journal_summaries",
        "personalized_recommendations",
        "voice_journal",
        "habit_predictions",
        "smart_reminders",
        "advanced_analytics",
        "wearable_sync",
        "calendar_integrations",
    ):
        assert is_feature_enabled(key) is False
        dep = require_feature(key)
        with pytest.raises(HTTPException) as exc_info:
            dep()
        assert exc_info.value.status_code == 501


def test_available_v1_features_are_enabled() -> None:
    for key in (
        "auth_accounts",
        "mood_tracking",
        "journal",
        "habit_engine",
        "basic_analytics",
        "guided_exercises",
    ):
        assert is_feature_enabled(key) is True
        require_feature(key)()
