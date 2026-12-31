from dataclasses import dataclass

from src.db import Database


@dataclass
class Player:
    """A competitor in the comp."""

    id: int
    points: int


class PlayerRepo:
    """Postgres queries for players."""

    def __init__(self, db: Database):
        self.db = db

    async def add_player(self, player_id: int):
        """Add a player to the competition."""
        await self.db.execute(
            """
            INSERT INTO Players (player_id, points)
            VALUES (%s, %s)
            ON CONFLICT DO NOTHING
            """,
            str(player_id),
            0,
        )

    async def get_player(self, player_id: int):
        await self.add_player(player_id)

        row = await self.db.record(
            """
            SELECT player_id, points
            FROM Players
            WHERE player_id = %s
            """,
            str(player_id),
        )
        return Player(*row) if row else None
