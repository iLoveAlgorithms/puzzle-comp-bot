from datetime import datetime, timedelta

import pytest

from src.repos.puzzle import Puzzle, PuzzleRepo
from src.utils.timeutil import TZ

NOW = datetime.now(TZ)

pytestmark = pytest.mark.integration


@pytest.fixture
def repo(clean_db):
    return PuzzleRepo(clean_db)


async def add(repo, id="W1_Logic", release=None, link=None):
    await repo.add_puzzle(
        id,
        "https://x/i.png",
        "forty-two",
        "John Doe",
        link,
        release or NOW + timedelta(days=1),
    )


def test_parse_id_sanity_check():
    p = Puzzle("W3_Logic", "https://hi.com.au", "forty-two", "Tim", None, NOW)
    assert p.week == 3
    assert p.type == "Logic"


async def test_add_and_get_puzzle(repo):
    release = NOW + timedelta(days=2)
    await add(repo, release=release)
    assert await repo.get_puzzle("W1_Logic") == Puzzle(
        "W1_Logic", "https://x/i.png", "forty-two", "John Doe", None, release
    )


async def test_missing_puzzle_returns_none(repo):
    assert await repo.get_puzzle("W1_Logic") is None


async def test_add_and_get_linked_puzzle(repo):
    release = NOW + timedelta(days=2)
    link = "https://github.com"
    await add(repo, release=release, link=link)
    assert await repo.get_puzzle("W1_Logic") == Puzzle(
        "W1_Logic", "https://x/i.png", "forty-two", "John Doe", link, release
    )


async def test_duplicate_add_puzzle(repo):
    await add(repo, release=NOW + timedelta(days=1))
    await add(repo, release=NOW + timedelta(days=2))
    assert (await repo.get_puzzle("W1_Logic")).release_time == NOW + timedelta(days=1)


async def test_get_puzzles(repo):
    await add(repo, "W2_Minipuzz", NOW + timedelta(days=12))  # Test the ordering
    await add(repo, "W1_Logic", NOW + timedelta(days=1))
    await add(repo, "W2_Logic", NOW + timedelta(days=8))
    assert [p.id for p in await repo.get_puzzles()] == [
        "W1_Logic",
        "W2_Logic",
        "W2_Minipuzz",
    ]


async def test_get_puzzles_empty(repo):
    assert await repo.get_puzzles() == []


async def test_get_releases(repo):
    await add(repo, "W1_Devilry", NOW - timedelta(hours=2))  # Due
    await add(repo, "W1_Riddle", NOW - timedelta(hours=1))  # Due
    await add(repo, "W1_Crossword", NOW + timedelta(days=2))  # Not due yet
    await add(repo, "W1_Jigsaw", NOW - timedelta(days=2))  # Already released
    await repo.mark_released("W1_Jigsaw")
    assert [p.id for p in await repo.get_releases()] == ["W1_Devilry", "W1_Riddle"]


async def test_mark_released(repo):
    await add(repo, release=NOW - timedelta(days=1))
    await repo.mark_released("W1_Logic")
    p = await repo.get_puzzle("W1_Logic")
    assert p.released is True
    assert p.release_time > NOW - timedelta(minutes=1)  #  update to real release time


async def test_update_release(repo):
    await add(repo)
    new = NOW + timedelta(days=5)
    await repo.update_release("W1_Logic", new)
    assert (await repo.get_puzzle("W1_Logic")).release_time == new


async def test_delete_puzzle(repo):
    await add(repo)
    await repo.delete_puzzle("W1_Logic")
    assert await repo.get_puzzle("W1_Logic") is None
