from dataclasses import dataclass
from zoneinfo import ZoneInfo
from datetime import date, datetime, time, timedelta
from psycopg.errors import UniqueViolation

from src.db.database import Database

TZ = ZoneInfo("Australia/Sydney")

@dataclass
class Puzzle:
    puzzle_id: str
    image_url: str
    answer: str
    author: str
    link: str | None
    release_time: datetime
    released: bool = False

    @property
    def release_week(self) -> int:
        return int(self.puzzle_id.split('_', 1)[0][1:])

    @property
    def type(self) -> str:
        return self.puzzle_id.split('_', 1)[1]

class PuzzleRepo:
    def __init__(self, db: Database):
        self.db = db

    async def add_puzzle(
        self,
        puzzle_id: str,
        image_url: str,
        answer: str,
        author: str,
        link: str | None,
        release_time: datetime,
    ) -> bool:
        try:
            await self.db.execute(
                """
                INSERT INTO Puzzles (puzzle_id, image_url, answer, author, link, release_time)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                puzzle_id, image_url, answer, author, link, release_time
            )
        except UniqueViolation:
            return False
        return True

    async def get_puzzle(self, puzzle_id: str) -> Puzzle | None:
        row = await self.db.record(
            """
            SELECT puzzle_id, image_url, answer, author, link, release_time, released
            FROM Puzzles
            WHERE puzzle_id = %s
            """,
            puzzle_id
        )
        return Puzzle(*row) if row else None

    async def list_puzzles(
        self,
        week: int | None = None,
        type: str | None = None
    ) -> list[Puzzle]:
        conditions: list[str] = []
        params: list = []

        week_condition = "regexp_replace(puzzle_id, 'w(\d+)_.*%', '\1')"
        if week is not None:
            conditions.append(f"{week_condition} = %s")
            params.append(str(week))

        type_condition = "regexp_replace(puzzle_id, 'w\d+_', '')"
        if type is not None:
            conditions.append(f"{type_condition} = %s")
            params.append(type)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        rows = await self.db.records(
            f"""
            SELECT
            SELECT puzzle_id, image_url, answer, author, link, release_time, released
            FROM Puzzles
            {where}
            ORDER by release_time
            """
        )
        return [Puzzle(*r) for r in rows]

    async def get_releases(self) -> list[Puzzle]:
        rows = await self.db.records(
            """
            SELECT puzzle_id, image_url, answer, author, link, release_time, released
            FROM Puzzles
            WHERE released = FALSE AND release_time <= NOW()
            ORDER by release_time
            """
        )
        return [Puzzle(*r) for r in rows]

    async def mark_released(self, puzzle_id: str) -> None:
        await self.db.execute(
            """
            UPDATE Puzzles
            SET released = TRUE
            WHERE puzzle_id = %s
            """,
            puzzle_id
        )


    async def delete_puzzle(self, puzzle_id: str) -> None:
        await self.db.execute(
            """
            DELETE FROM Puzzles
            WHERE puzzle_id = %s
            """,
            puzzle_id
        )