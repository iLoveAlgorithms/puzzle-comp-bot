from __future__ import annotations

import json
from pathlib import Path
from datetime import date, datetime, time, timedelta
from typing import Any, ClassVar
from zoneinfo import ZoneInfo
from enum import Enum, auto

SETTINGS_PATH = Path("src/settings/settings.json")
TZ = ZoneInfo("Australia/Sydney")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

class Status(Enum):
    INACTIVE = auto()
    UPCOMING = auto()
    CONCLUDED = auto()
    ACTIVE = auto()

class Settings:

    _instance: ClassVar[Settings | None] = None

    name: str | None
    start_date: date | None
    weeks: int
    release_time: time
    channel_id: int
    reminder: timedelta | None
    schedule: dict[str, list[str]]

    # DEFAULT MESSAGE
    # PING ROLE
    # POINTS SCORING SYSTEM

    _FIELDS: ClassVar[tuple[str, ...]] = (
        "name",
        "start_date",
        "weeks",
        "release_time",
        "channel_id",
        "reminder",
        "schedule"
    )

    def __new__(cls) -> Settings:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._load()
            cls._instance = inst
        return cls._instance
    
    # ---------- derived values ----------
    @property
    def status(self) -> Status:
        if self.name is None or self.start_date is None:
            return Status.INACTIVE
        today = datetime.now(TZ).date()
        if today < self.start_date:
            return Status.UPCOMING
        elif today >= self.end_date:
            return Status.CONCLUDED

        return Status.ACTIVE
    
    @property
    def status_text(self) -> str:
        today = datetime.now(TZ).date()
        match self.status:
            case Status.INACTIVE:
                return "No comp active"
            case Status.UPCOMING:
                n = (self.start_date - today).days
                return f"Starts in {n} day{'s' * (n != 1)}"
            case Status.CONCLUDED:
                n = (today - self.end_date).days + 1
                return f"Ended {n} day{'s' * (n != 1)} ago"
            case Status.ACTIVE:
                return f"{today:%A} Week {self.week()}"
    
    @property
    def is_setup(self) -> bool:
        return self.status is not Status.INACTIVE    
    
    @property
    def end_date(self) -> date | None:
        if self.start_date is None:
            return None
        return self.start_date + timedelta(weeks=self.weeks)

    @property
    def puzzle_types(self) -> list[str]:
        return list(dict.fromkeys(t for ts in self.schedule.values() for t in ts))

    def week(self, curr: date | None = None) -> int | None:
        if not self.is_setup:
            return None
        curr = curr or datetime.now(TZ).date()
        if curr < self.start_date or curr >= self.end_date:
            return None
        return (curr - self.start_date).days // 7 + 1

    def week_start(self, week: int) -> date:
        return self.start_date + timedelta(weeks=week - 1)
    
    def release_datetime(self, week: int, puzzle_type: str) -> datetime | None:
        if self.start_date is None:
            return None
        for day, types in self.schedule.items():
            if puzzle_type in types:
                offset = (DAYS.index(day) - self.start_date.weekday()) % 7
                d = self.start_date + timedelta(weeks=week - 1, days=offset)
                return datetime.combine(d, self.release_time, tzinfo=TZ)
        return None

    # ---------- update settings ----------
    def update(self, **changes: Any) -> None:
        invalid = set(changes) - set(self._FIELDS)
        if invalid:
            raise AttributeError(f"invalid fields: {', '.join(sorted(invalid))}")
        for key, value in changes.items():
            setattr(self, key, value)    
        self._save()

    def start(self, name: str, start_date: date) -> bool:
        if self.is_setup:
            return False
        self.update(name=name, start_date=start_date)
        return True

    def end(self) -> bool:
        if not self.is_setup:
            return False
        self.update(name=None, start_date=None)
        return True

    def reload(self) -> None:
        self._load()

    # ---------- persistence ----------
    def _load(self) -> None:
        s = json.loads(SETTINGS_PATH.read_text())
        self.name = s["name"]
        self.start_date = date.fromisoformat(s["start_date"]) if s["start_date"] else None
        self.weeks = s["weeks"]
        self.release_time = time.fromisoformat(s["release_time"])
        self.channel_id = s["channel_id"]
        self.reminder = timedelta(hours=s["reminder_hours"]) if s["reminder_hours"] else None
        self.schedule = s["schedule"]

    def _save(self) -> None:
        payload = {
            "name": self.name,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "weeks": self.weeks,
            "release_time": self.release_time.strftime("%H:%M"),
            "channel_id": self.channel_id,
            "reminder_hours": int(self.reminder.total_seconds() // 3600) if self.reminder else None,
            "schedule": self.schedule,
        }
        tmp = SETTINGS_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2))
        tmp.replace(SETTINGS_PATH)  # atomic swap