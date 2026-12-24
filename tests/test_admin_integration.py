from datetime import date, datetime, time
from unittest.mock import AsyncMock, MagicMock

import pytest
import time_machine

from src.cogs.admin import Admin
from src.comp import Comp
from src.repos.puzzle import Puzzle, PuzzleRepo
from src.utils.timeutil import TZ

START = date(2026, 12, 21)  # Is a Monday, comp ends March 1st


pytestmark = pytest.mark.integration


def create(id):
    return Puzzle(
        id,
        "https://x/i.png",
        "forty-two",
        "John Doe",
        None,
        datetime.combine(START, time(17, 0, tzinfo=TZ)),
    )


@pytest.fixture(autouse=True)
def _clock():
    # A week before the comp, so every release is in the future
    with time_machine.travel(datetime(2026, 12, 14, 12, tzinfo=TZ), tick=False):
        yield


def make_interaction():
    i = MagicMock()
    i.response.is_done.return_value = False
    i.response.send_message = AsyncMock()
    i.response.defer = AsyncMock()
    i.followup.send = AsyncMock()
    return i


@pytest.fixture
def admin(clean_db):
    bot = MagicMock()
    bot.db = clean_db
    bot.comp = Comp()
    bot.comp.start("T3", START)
    return Admin(bot)


async def test_add_puzzle_saved_in_db(admin, clean_db):
    expected = create("W1_Logic")
    i = make_interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", expected.url, expected.answer, expected.writer
    )

    res = await PuzzleRepo(clean_db).get_puzzle("W1_Logic")
    assert res is not None
    assert res == expected


async def test_add_duplicate_puzzle(admin, clean_db):
    i = make_interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    i = make_interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    i.followup.send.assert_awaited_once()
    assert len(await PuzzleRepo(clean_db).get_puzzles()) == 1


@pytest.mark.integration
async def test_delete_puzzle(admin, clean_db):
    i = make_interaction()
    await Admin.add_puzzle.callback(
        admin, i, 1, "Logic", "https://x/i.png", "forty-two", "John Doe"
    )

    await Admin.delete_puzzle.callback(admin, make_interaction(), 1, "Logic")
    res = await PuzzleRepo(clean_db).get_puzzle("W1_Logic")
    assert res is None
