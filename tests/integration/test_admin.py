from unittest.mock import MagicMock

import pytest

from src.cogs.admin import Admin
from src.comp import Comp
from src.repos.puzzle import PuzzleRepo
from tests.constants import START

pytestmark = pytest.mark.integration


@pytest.fixture
def admin(db):
    bot = MagicMock()
    bot.db = db
    bot.comp = Comp()
    bot.comp.start("T3", START)
    return Admin(bot)


async def test_add_puzzle_saved_in_db(admin, db, interaction, puzzle):
    expected = puzzle(release_time=admin.comp.release_datetime(1, "Logic"))
    await Admin.add_puzzle.callback(
        admin, interaction(), 1, "Logic", expected.url, expected.answer, expected.writer
    )
    assert await PuzzleRepo(db).get_puzzle("W1_Logic") == expected


async def test_add_duplicate_puzzle(admin, db, interaction):
    i = interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    i = interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    i.followup.send.assert_awaited_once()
    assert len(await PuzzleRepo(db).get_puzzles()) == 1


async def test_delete_puzzle(admin, db, interaction):
    i = interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    await Admin.delete_puzzle.callback(admin, interaction(), 1, "Logic")
    res = await PuzzleRepo(db).get_puzzle("W1_Logic")
    assert res is None
