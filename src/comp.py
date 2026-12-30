"""Tracks comp configurations and properties of comp."""

from __future__ import annotations

import copy
import json
import re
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
    "release_text": (
        "## Week {week} {type}\n"
        "**NO SPOILERS PLEASE**\n"
        'Submit your answer by dming bot "/submit with [youranswer]"\n'
        "You can ask for hints once top 5 has been taken - you will be notified!\n"
        "TODO: POINTS SYSTEM\n"
        "{link}"
        "-----\n"
    ),
    "reminder_text": (
        "Week {week}'s {day} puzzle releases in {hours} hours!\n"
        "Use /add_puzzle to add the puzzle!"
    ),
}


class Status(Enum):
    """What the current phase of the comp is. INACTIVE means no comp configured."""

    INACTIVE = auto()
    UPCOMING = auto()
    CONCLUDED = auto()
    ACTIVE = auto()


class Comp:
    """Singleton class to hold the settings of the running comp.

    Only one comp can run at a time, and the settings for the comp are stored in the JSON file.
    """

    _instance: ClassVar[Comp | None] = None

    name: str | None
    start_date: date | None
    weeks: int
    release_time: time
    channel_id: int
    reminder: timedelta | None
    reminder_channel: int
    schedule: dict[str, list[str]]
    release_text: str
    reminder_text: str
    _listeners: list[Callable[[], None]]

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
        "release_text",
        "reminder_text",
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
        """Phase of comp. Comp is CONCLUDED until end() is called."""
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
        """The first day after the comp, or None if no comp. Comp is over on this date."""
        if self.start_date is None:
            return None
        return self.start_date + timedelta(weeks=self.weeks)

    @property
    def puzzle_types(self) -> list[str]:
        return list(dict.fromkeys(t for ts in self.schedule.values() for t in ts))

    def week(self, curr: date | None = None) -> int:
        """The week of the comp on the given date, or the current date if no input.

        Returns 0 if comp hasn't started, and weeks + 1 if the comp has finished.
        """
        if not self.is_setup:
            return 0
        curr = curr or now().date()
        if curr < self.start_date:
            return 0
        return min((curr - self.start_date).days // 7 + 1, self.weeks + 1)

    def week_error(self, week: int) -> str | None:
        """Returns the reason a puzzle can't be added to a week, or None if it can."""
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
        """The datetime of a puzzle release given its week and type.

        Returns None if the type is unknown in the schedule.
        """
        if self.start_date is None:
            return None
        for day, types in self.schedule.items():
            if puzzle_type in types:
                return self.resolve_datetime(week, DAYS.index(day), self.release_time)
        return None

    def release_message(self, puzzle) -> str:
        """Fill in the release template. Unknown placeholders are left as typed.

        {link} becomes a full line when puzzle has a link, otherwise nothing.
        """
        link = f"💻 Interactive version:\n<{puzzle.link}>\n" if puzzle.link else ""
        values = {
            "week": puzzle.week,
            "type": puzzle.type,
            "id": puzzle.id,
            "writer": puzzle.writer,
            "link": link,
            "comp": self.name,
        }
        return re.sub(
            r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), self.release_text
        )

    def reminder_message(self, due: datetime) -> str:
        """Fill in the reminder template for the puzzle releasing at `due`."""
        values = {
            "week": self.week(due.date()),
            "day": DAYS[due.weekday()],
            "hours": int(self.reminder.total_seconds() // 3600),
        }
        return re.sub(
            r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), self.reminder_text
        )

    # ---------- update  ----------
    def update(self, **changes: Any) -> None:
        """Set comp fields, then save it to disk and notify observers of comp.

        A failed observer is logged and skipped, but the comp is still updated.
        """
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
        """Add observer to update() that calls fn()."""
        self._listeners.append(fn)

    def unsubscribe(self, fn: Callable[[], None]) -> None:
        if fn in self._listeners:
            self._listeners.remove(fn)

    def start(self, name: str, start_date: date) -> bool:
        """Start a comp. Returns False if one already exists."""
        if self.is_setup:
            return False
        self.update(name=name, start_date=start_date)
        return True

    def end(self) -> bool:
        """End the comp. Returns False if there isn't one."""
        if not self.is_setup:
            return False
        self.update(name=None, start_date=None)
        return True

    # def reload(self) -> None:
    #     self._load()

    # ---------- persistence ----------
    def _load(self) -> None:
        if COMP_PATH.exists():
            c = json.loads(COMP_PATH.read_text())
        else:
            c = copy.deepcopy(DEFAULTS)
        self.name = c["name"]
        self.start_date = (
            date.fromisoformat(c["start_date"]) if c["start_date"] else None
        )
        self.weeks = c["weeks"]
        self.release_time = time.fromisoformat(c["release_time"])
        self.channel_id = c["channel_id"]
        self.reminder = (
            timedelta(hours=c["reminder_hours"]) if c["reminder_hours"] else None
        )
        self.reminder_channel = c["reminder_channel"]
        self.schedule = c["schedule"]
        self.release_text = c["release_text"]
        self.reminder_text = c["reminder_text"]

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
            "release_text": self.release_text,
            "reminder_text": self.reminder_text,
        }
        tmp = COMP_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2))
        tmp.replace(COMP_PATH)  # atomic swap
