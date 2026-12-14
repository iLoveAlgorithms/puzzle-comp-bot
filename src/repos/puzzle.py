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

    async def get_scheduled(self) -> list[Puzzle]:
        rows = await self.db.records(
            """
            SELECT puzzle_id, image_url, answer, author, link, release_time, released
            FROM PUZZLES
            WHERE released = FALSE AND release_time <= NOW()
            ORDER by release_time
            """
        )
        return [Puzzle(*r) for r in rows]

    async def mark_released(self, puzzle_id: str) -> None:
        await self.db.execute(
            """
            UPDATE Puzzles
            SET released = True
            WHERE puzzle_id = %s
            """,
            puzzle_id
        )