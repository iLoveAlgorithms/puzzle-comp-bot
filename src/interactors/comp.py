from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from psycopg.errors import UniqueViolation

from src.db.database import Database

TZ = ZoneInfo("Australia/Sydney")

@dataclass
class Comp:
    name: str
    channel_id: int
    start_date: date
    end_date: date
    release_time: time
    alert: timedelta | None

    def week(self, curr: date = datetime.now(TZ).date()) -> int:
        if curr < self.start_date:
            return 0
        if curr >= self.end_date:
            return 0

        return (curr - self.start_date).days // 7 + 1

async def get_comp(db: Database) -> Comp | None:
    row = await db.record(
        "SELECT name, channel_id, start_date, end_date, release_time, alert FROM Comp"
    )
    if row is None:
        return None

    comp = Comp(*row)
    if comp.end_date < datetime.now(TZ).date():
        await db.execute("DELETE FROM comp")
        return None
    return comp

async def set_comp(
    db: Database,
    name: str,
    channel_id: int,
    start_date: date,
    end_date: date,
    release_time: time,
    alert: timedelta | None = timedelta(days=1),
) -> bool:
    try:
        await db.execute(
            """
            INSERT INTO Comp (name, channel_id, start_date, end_date, release_time, alert)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            name.replace(" ", "_"), channel_id, start_date, end_date, release_time, alert
        )
    except UniqueViolation:
        return False
    return True

async def set_alert(db: Database, alert: datetime | None) -> None:
    await db.execute("UPDATE comp SET alert = %s", alert)


async def clear_comp(db: Database) -> bool:
    row = await db.record("DELETE FROM comp RETURNING name")
    return row is not None
