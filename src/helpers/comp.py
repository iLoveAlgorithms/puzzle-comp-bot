import json
from pathlib import Path
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

SETTINGS = Path("settings.json")
TZ = ZoneInfo("Australia/Sydney")

@dataclass
class Comp:
    name: str | None
    start_date: date | None
    weeks: int
    release_time: time
    reminder: timedelta | None
    schedule: dict[str, list[str]]

    @property
    def active(self) -> bool:
        return self.name is not None and self.start_date is not None
    
    @property
    def end_date(self) -> date | None:
        if not self.active:
            return None
        return self.start_date + timedelta(weeks=self.weeks)

    @property
    def puzzle_types(self) -> list[str]:
        return list(dict.fromkeys(t for ts in self.schedule.values() for t in ts))
    
    def week(self, curr: date | None = None) -> int:
        if not self.active:
            return 0
        curr = curr or datetime.now(TZ).date()
        if curr < self.start_date or curr >= self.end_date:
            return 0

        return (curr - self.start_date).days // 7 + 1

def load_comp() -> Comp:
    s = json.loads(SETTINGS.read_text())
    return Comp (
        name=s["name"],
        start_date=date.fromisoformat(s["start_date"]) if s["start_date"] else None,
        weeks=s["weeks"],
        release_time=time.fromisoformat(s["release_time"]),
        reminder=timedelta(hours=s["reminder_hours"]) if s["reminder_hours"] else None,
        schedule=s["schedule"],
    )

def save_comp(c: Comp) -> None:
    payload = {
        "name": c.name,
        "start_date": c.start_date.isoformat() if c.start_date else None,
        "weeks": c.weeks,
        "release_time": c.release_time.strftime("%H:%M"),
        "reminder_hours": int(c.reminder.total_seconds() // 3600) if c.reminder else None,
        "schedule": c.schedule,
    }
    tmp = SETTINGS.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2))
    tmp.replace(SETTINGS)  # atomic swap


def clear_comp(c: Comp) -> bool:
    if not c.active:
        return False
    save_comp(replace(c, name=None, start_date=None))
    return True
