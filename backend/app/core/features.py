from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from fastapi import HTTPException, status

FeatureState = Literal["available", "coming_soon", "planned"]


@dataclass(frozen=True)
class FeatureDefinition:
    """Metadata describing a WellNest product capability and its release state."""

    key: str
    name: str
    description: str
    section: str
    state: FeatureState

    @property
    def enabled(self) -> bool:
        return self.state == "available"


FEATURE_REGISTRY: tuple[FeatureDefinition, ...] = (
    # Version 1 core features (enabled as their implementation phases complete)
    FeatureDefinition(
        key="auth_accounts",
        name="Accounts & Privacy Controls",
        description="Secure registration, login, data export, and permanent account deletion.",
        section="profile",
        state="available",
    ),
    FeatureDefinition(
        key="mood_tracking",
        name="Mood Tracking",
        description="Quick 5-point neutral mood logging with optional feeling tags and history.",
        section="wellness",
        state="available",
    ),
    FeatureDefinition(
        key="journal",
        name="Private Journal",
        description="Distraction-free private journaling with tags, search, and filtering.",
        section="wellness",
        state="available",
    ),
    FeatureDefinition(
        key="habit_engine",
        name="Custom Habit Engine",
        description=(
            "Configurable habits with 6 tracking types, independent schedules, "
            "challenges, and streak history."
        ),
        section="habits",
        state="available",
    ),
    FeatureDefinition(
        key="basic_analytics",
        name="Progress Visualizations",
        description="Mood timeline, activity heatmap, completion rates, streaks, and summaries.",
        section="progress",
        state="available",
    ),
    FeatureDefinition(
        key="guided_exercises",
        name="Mindfulness & Breathing Toolkit",
        description="Guided breathing, grounding, and relaxation exercises with optional logging.",
        section="wellness",
        state="available",
    ),
    FeatureDefinition(
        key="rule_based_insights",
        name="Weekly Activity Summaries",
        description="Honest summaries computed directly from your recorded moods and habits.",
        section="insights",
        state="available",
    ),
    # Coming Soon — UI previews in Version 1 (SRS §3.2)
    FeatureDefinition(
        key="ai_insights",
        name="AI-Powered Personal Insights",
        description=(
            "Pattern-aware weekly reflections generated thoughtfully from your "
            "historical check-ins."
        ),
        section="insights",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="sentiment_analysis",
        name="Advanced Journal Sentiment Analysis",
        description="Private emotional tone trends across your journal entries over time.",
        section="wellness",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="ai_journal_summaries",
        name="AI-Generated Journal Summaries",
        description="Concise monthly and weekly recaps of key themes from your writing.",
        section="wellness",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="personalized_recommendations",
        name="Personalized Recommendations",
        description="Tailored routine and mindfulness suggestions based on your goals.",
        section="insights",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="voice_journal",
        name="Voice Journaling",
        description="Record spoken reflections and transcribe them privately into your journal.",
        section="wellness",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="habit_predictions",
        name="Advanced Habit Pattern Analysis & Predictions",
        description="Discover which days and routines support your strongest habit consistency.",
        section="habits",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="smart_reminders",
        name="Smart Reminders & Notification Customization",
        description="Gentle, customizable check-in reminders aligned with your daily schedule.",
        section="profile",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="advanced_analytics",
        name="Advanced Analytics & Downloadable Reports",
        description="Deep multi-month correlation views and formatted PDF/CSV progress reports.",
        section="progress",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="additional_mindfulness",
        name="Additional Mindfulness Programs",
        description="Multi-day guided mindfulness series for focus, rest, and calm.",
        section="wellness",
        state="coming_soon",
    ),
    FeatureDefinition(
        key="more_guided_activities",
        name="More Guided Wellness Activities",
        description="Expanded audio-free and interactive reflection exercises.",
        section="wellness",
        state="coming_soon",
    ),
    # Planned — Future Expansion Roadmap (SRS §3.3)
    FeatureDefinition(
        key="wearable_sync",
        name="Wearable Integrations",
        description="Optional sync with sleep and activity data from supported wearables.",
        section="roadmap",
        state="planned",
    ),
    FeatureDefinition(
        key="calendar_integrations",
        name="Calendar Integrations",
        description="Align personal habit blocks and wellness routines with your calendar.",
        section="roadmap",
        state="planned",
    ),
    FeatureDefinition(
        key="cross_device_sync",
        name="Cross-Device Synchronization Enhancements",
        description="Real-time background sync and offline-ready mobile continuity.",
        section="roadmap",
        state="planned",
    ),
    FeatureDefinition(
        key="advanced_personalization",
        name="Advanced Personalization",
        description="Adaptive layouts, custom dashboard modules, and tailored themes.",
        section="roadmap",
        state="planned",
    ),
    FeatureDefinition(
        key="wellness_templates",
        name="Additional Wellness Programs & Habit Templates",
        description="Curated starter habit bundles and structured wellness programs.",
        section="roadmap",
        state="planned",
    ),
)

FEATURES_BY_KEY: dict[str, FeatureDefinition] = {f.key: f for f in FEATURE_REGISTRY}


def is_feature_enabled(feature_key: str) -> bool:
    """Return True only when the feature exists and is marked available."""
    feature = FEATURES_BY_KEY.get(feature_key)
    return bool(feature and feature.enabled)


def require_feature(feature_key: str) -> Callable[[], None]:
    """FastAPI dependency that blocks access to unimplemented/disabled features."""

    def _dependency() -> None:
        if not is_feature_enabled(feature_key):
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="This feature is not available in WellNest Version 1.",
            )

    return _dependency
