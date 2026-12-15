from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def resolve_zoneinfo(tz_name: str | None) -> tuple[ZoneInfo, str]:
    """Resolve an IANA timezone string safely, falling back to UTC if unknown."""
    candidate = (tz_name or "UTC").strip() or "UTC"
    try:
        return ZoneInfo(candidate), candidate
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC"), "UTC"


def user_now_and_today(
    tz_name: str | None,
    now_utc: datetime | None = None,
) -> tuple[datetime, date, str]:
    """Return (utc_now, local_date_in_user_tz, resolved_tz_name)."""
    utc_now = now_utc.astimezone(UTC) if now_utc is not None else datetime.now(UTC)
    tz, resolved_name = resolve_zoneinfo(tz_name)
    local_dt = utc_now.astimezone(tz)
    return utc_now, local_dt.date(), resolved_name


def iso_week_bounds(anchor_date: date) -> tuple[date, date]:
    """Return (monday, sunday) for the ISO week containing anchor_date."""
    monday = anchor_date - timedelta(days=anchor_date.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday
