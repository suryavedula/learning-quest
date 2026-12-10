from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from app.config import get_settings


def today_local(now_utc: datetime | None = None) -> date:
    now = now_utc or datetime.now(timezone.utc)
    return now.astimezone(ZoneInfo(get_settings().tz)).date()
