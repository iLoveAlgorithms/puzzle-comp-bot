from dataclasses import dataclass
from datetime import datetime

from psycopg.errors import UniqueViolation

from src.db import Database


@dataclass
class Puzzle:
    """A puzzle that has been added to the comp. The id is 'W{week}_{type}'."""

    id: str
    url: str
    answer: str
    writer: str
    link: str | None
    release_time: datetime
    released: bool = False

    @property
    def week(self) -> int:
        return int(self.id.split("_", 1)[0][1:])

    @property
    def type(self) -> str:
        return self.id.split("_", 1)[1]


class PuzzleRepo:
    """Postgres queries for puzzles."""

    def __init__(self, db: Database):
        self.db = db

    async def add_puzzle(
        self,
        puzzle_id: str,
        image_url: str,
        answer: str,
        writer: str,
        link: str | None,
        release_time: datetime,
    ) -> bool:
        """Insert a puzzle. Returns False if the id already exists."""
        try:
            await self.db.execute(
                """
                INSERT INTO Puzzles (puzzle_id, image_url, answer, writer, link, release_time)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                puzzle_id,
                image_url,
                answer,
                writer,
                link,
                release_time,
            )
        except UniqueViolation:
            return False
        return True

    async def get_puzzle(self, puzzle_id: str) -> Puzzle | None:
        row = await self.db.record(
            """
            SELECT puzzle_id, image_url, answer, writer, link, release_time, released
            FROM Puzzles
            WHERE puzzle_id = %s
            """,
            puzzle_id,
        )
        return Puzzle(*row) if row else None

    async def get_most_recent_puzzle(self) -> Puzzle | None:
        row = await self.db.record(
            """
            SELECT puzzle_id, image_url, answer, writer, link, release_time, released
            FROM Puzzles
            WHERE released = TRUE
            ORDER BY release_time DESC
            LIMIT 1
            """
        )
        return Puzzle(*row) if row else None

    async def get_puzzles(self) -> list[Puzzle]:
        rows = await self.db.records(
            """
            SELECT puzzle_id, image_url, answer, writer, link, release_time, released
            FROM Puzzles
            ORDER BY release_time
            """
        )
        return [Puzzle(*r) for r in rows]

    async def get_releases(self) -> list[Puzzle]:
        """Get unreleased puzzles whose release time has passed."""
        rows = await self.db.records(
            """
            SELECT puzzle_id, image_url, answer, writer, link, release_time, released
            FROM Puzzles
            WHERE released = FALSE AND release_time <= NOW()
            ORDER BY release_time
            """
        )
        return [Puzzle(*r) for r in rows]

    async def mark_released(self, puzzle_id: str):
        """Flag a puzzle as released and stamp release_time with the actual release time."""
        await self.db.execute(
            """
            UPDATE Puzzles
            SET released = TRUE,
                release_time = NOW()
            WHERE puzzle_id = %s
            """,
            puzzle_id,
        )

    async def update_release(self, puzzle_id: str, release_time: datetime):
        """Reschedule the release_time for a puzzle."""
        await self.db.execute(
            """
            UPDATE Puzzles
            SET release_time = %s
            WHERE puzzle_id = %s
            """,
            release_time,
            puzzle_id,
        )

    async def delete_puzzle(self, puzzle_id: str):
        await self.db.execute(
            """
            DELETE FROM Puzzles
            WHERE puzzle_id = %s
            """,
            puzzle_id,
        )
