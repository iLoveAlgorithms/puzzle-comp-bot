from datetime import date, datetime, time
from unittest.mock import MagicMock

import pytest

from src.cogs.admin import Admin
from src.comp import Comp
from src.repos.puzzle import Puzzle, PuzzleRepo
from src.utils.timeutil import TZ

pytestmark = pytest.mark.integration

START = date(2026, 12, 21)  # Is a Monday, comp ends March 1st


def create(id):
    return Puzzle(
        id,
        "https://x/i.png",
        "forty-two",
        "John Doe",
        None,
        datetime.combine(START, time(17, 0, tzinfo=TZ)),
    )


@pytest.fixture
def admin(db):
    bot = MagicMock()
    bot.db = db
    bot.comp = Comp()
    bot.comp.start("T3", START)
    return Admin(bot)


async def test_add_puzzle_saved_in_db(admin, db, interaction):
    expected = create("W1_Logic")
    i = interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", expected.url, expected.answer, expected.writer
    )

    res = await PuzzleRepo(db).get_puzzle("W1_Logic")
    assert res is not None
    assert res == expected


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


@pytest.mark.integration
async def test_delete_puzzle(admin, db, interaction):
    i = interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    await Admin.delete_puzzle.callback(admin, interaction(), 1, "Logic")
    res = await PuzzleRepo(db).get_puzzle("W1_Logic")
    assert res is None
