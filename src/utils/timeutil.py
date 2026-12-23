from datetime import date, datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Australia/Sydney")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DATE_FORMAT = "%d/%m/%Y"
DATETIME_FORMAT = "%d/%m/%Y %H:%M"


def now() -> datetime:
    return datetime.now(TZ)


def time_error(new_dt: datetime, old_dt: datetime) -> str | None:
    if new_dt <= now():
        return "New time must be in the future!"
    if new_dt == old_dt:
        return "No modification to time given!"
    return None


def get_next_date(text: str) -> date | None:
    today = now().date()
    try:
        d = datetime.strptime(f"{text}/{today.year}", DATE_FORMAT).date()
    except ValueError:
        return None
    return d if d >= today else d.replace(year=today.year + 1)
