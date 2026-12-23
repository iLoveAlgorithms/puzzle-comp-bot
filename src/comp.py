from __future__ import annotations

import copy
import json
import traceback
from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from enum import Enum, auto
from pathlib import Path
from typing import Any, ClassVar, Self

from src.config import config
from src.utils.timeutil import DAYS, TZ, now

COMP_PATH = Path("data/comp.json")
DEFAULTS = {
    "name": None,
    "start_date": None,
    "weeks": 10,
    "release_time": "17:00",
    "channel_id": int(config["CHANNEL_ID"]),
    "reminder_hours": 24,
    "reminder_channel": int(config["REMINDER_CHANNEL"]),
    "schedule": {
        "Monday": ["Logic", "Rebus"],
        "Tuesday": [],
        "Wednesday": ["Cryptic"],
        "Thursday": [],
        "Friday": ["Minipuzz"],
        "Saturday": [],
        "Sunday": [],
    },
}


class Status(Enum):
    INACTIVE = auto()
    UPCOMING = auto()
    CONCLUDED = auto()
    ACTIVE = auto()


class Comp:
    _instance: ClassVar[Comp | None] = None

    name: str | None
    start_date: date | None
    weeks: int
    release_time: time
    channel_id: int
    reminder: timedelta | None
    reminder_channel: int
    schedule: dict[str, list[str]]
    _listeners: list[Callable[[], None]]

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
        "reminder_channel",
        "schedule",
    )

    def __new__(cls) -> Self:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._listeners = []
            inst._load()
            cls._instance = inst
        return cls._instance

    # ---------- derived values ----------
    @property
    def status(self) -> Status:
        if self.name is None or self.start_date is None:
            return Status.INACTIVE
        today = now().date()
        if today < self.start_date:
            return Status.UPCOMING
        elif today >= self.end_date:
            return Status.CONCLUDED

        return Status.ACTIVE

    @property
    def status_text(self) -> str:
        today = now().date()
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

    def week(self, curr: date | None = None) -> int:
        if not self.is_setup:
            return 0
        curr = curr or now().date()
        if curr < self.start_date:
            return 0
        return min((curr - self.start_date).days // 7 + 1, self.weeks + 1)

    def week_error(self, week: int) -> str | None:
        if not self.is_setup:
            return "No comp running!"
        if week > self.weeks:
            return "Invalid week!"
        if week < self.week():
            return "Week has already passed!"
        return None

    def resolve_datetime(self, week: int, weekday: int, time: time) -> datetime:
        week_start = self.start_date + timedelta(weeks=week - 1)
        day = week_start + timedelta(days=weekday)
        return datetime.combine(day, time, tzinfo=TZ)

    def release_datetime(self, week: int, puzzle_type: str) -> datetime | None:
        if self.start_date is None:
            return None
        for day, types in self.schedule.items():
            if puzzle_type in types:
                return self.resolve_datetime(week, DAYS.index(day), self.release_time)
        return None

    # ---------- update  ----------
    def update(self, **changes: Any) -> None:
        invalid = set(changes) - set(self._FIELDS)
        if invalid:
            raise AttributeError(f"invalid fields: {', '.join(sorted(invalid))}")
        for key, value in changes.items():
            setattr(self, key, value)
        self._save()
        for fn in self._listeners:
            try:
                fn()
            except Exception:  # noqa: BLE001
                traceback.print_exc()

    def subscribe(self, fn: Callable[[], None]) -> None:
        self._listeners.append(fn)

    def unsubscribe(self, fn: Callable[[], None]) -> None:
        if fn in self._listeners:
            self._listeners.remove(fn)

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

    # def reload(self) -> None:
    #     self._load()

    # ---------- persistence ----------
    def _load(self) -> None:
        if COMP_PATH.exists():
            s = json.loads(COMP_PATH.read_text())
        else:
            s = copy.deepcopy(DEFAULTS)
        self.name = s["name"]
        self.start_date = (
            date.fromisoformat(s["start_date"]) if s["start_date"] else None
        )
        self.weeks = s["weeks"]
        self.release_time = time.fromisoformat(s["release_time"])
        self.channel_id = s["channel_id"]
        self.reminder = (
            timedelta(hours=s["reminder_hours"]) if s["reminder_hours"] else None
        )
        self.reminder_channel = s["reminder_channel"]
        self.schedule = s["schedule"]

    def _save(self) -> None:
        COMP_PATH.parent.mkdir(parents=True, exist_ok=True)  # if data/ doesn't exist
        payload = {
            "name": self.name,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "weeks": self.weeks,
            "release_time": self.release_time.strftime("%H:%M"),
            "channel_id": self.channel_id,
            "reminder_hours": int(self.reminder.total_seconds() // 3600)
            if self.reminder
            else None,
            "reminder_channel": self.reminder_channel,
            "schedule": self.schedule,
        }
        tmp = COMP_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2))
        tmp.replace(COMP_PATH)  # atomic swap
