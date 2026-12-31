from dataclasses import dataclass
from datetime import datetime

from src.db import Database


@dataclass
class Submission:
    """A submission to a puzzle by a player."""

    player_id: int
    puzzle_id: str
    guess: str
    accepted: bool
    submission_time: datetime


class SubmissionRepo:
    """Postgres queries for players."""

    def __init__(self, db: Database):
        self.db = db

    async def create_submission(
        self,
        player_id: int,
        puzzle_id: str,
        guess: str,
        accepted: bool,
        submission_time: datetime,
    ):
        """Add a player's submission to a puzzle."""
        await self.db.execute(
            """
            INSERT INTO Submissions (player_id, puzzle_id, guess, accepted, submission_time)
            VALUES (%s, %s, %s, %s, %s)
            """,
            str(player_id),
            puzzle_id,
            guess,
            accepted,
            submission_time,
        )

    async def get_correct_submissions(self, puzzle_id: str) -> list[Submission]:
        rows = await self.db.records(
            """
            SELECT player_id, puzzle_id, guess, accepted, submission_time
            FROM Submissions 
            WHERE accepted = True AND puzzle_id = %s
            ORDER BY release_time
            """,
            puzzle_id,
        )
        return [Submission(*r) for r in rows]
