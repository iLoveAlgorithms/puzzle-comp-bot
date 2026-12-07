from dataclasses import dataclass
from zoneinfo import ZoneInfo

from psycopg.errors import UniqueViolation

from src.db.database import Database
from src.interactors.comp import get_comp

TZ = ZoneInfo("Australia/Sydney")

@dataclass
class Puzzle:
    puzzle_id: str
    image_url: str
    answer: str
    author: str
    link: str | None

async def add_puzzle(
    db: Database,
    puzzle_id: str,
    image_url: str,
    answer: str,
    author: str,
    link: str | None
) -> bool:
    try:
        await db.execute(
            """
            INSERT INTO Puzzles (puzzle_id, image_url, answer, author, link)
            VALUES (%s, %s, %s, %s, %s)
            """,
            puzzle_id, image_url, answer, author, link
        )
    except UniqueViolation:
        return False
    return True
