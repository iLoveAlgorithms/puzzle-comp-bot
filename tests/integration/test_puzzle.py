from datetime import datetime, timedelta

import pytest

from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import TZ

pytestmark = pytest.mark.integration

NOW = datetime.now(TZ)


@pytest.fixture
def repo(db):
    return PuzzleRepo(db)


async def add(repo, p):
    await repo.add_puzzle(
        p.id,
        p.url,
        p.answer,
        p.writer,
        p.link,
        p.release_time,
    )


async def test_add_and_get_puzzle(repo, puzzle):
    p = puzzle(release_time=NOW + timedelta(days=2))
    await add(repo, p)
    assert await repo.get_puzzle("W1_Logic") == p


async def test_add_and_get_linked_puzzle(repo, puzzle):
    p = puzzle(link="https://github.com", release_time=NOW + timedelta(days=2))
    await add(repo, p)
    assert await repo.get_puzzle("W1_Logic") == p


async def test_missing_puzzle_returns_none(repo):
    assert await repo.get_puzzle("W1_Logic") is None


async def test_duplicate_add_puzzle(repo, puzzle):
    first = puzzle(release_time=NOW + timedelta(days=1))
    await add(repo, first)
    assert (
        await repo.add_puzzle(first.id, "u", "a", "w", None, NOW + timedelta(days=2))
    ) is False
    assert await repo.get_puzzle(first.id) == first


async def test_get_puzzles_ordered(repo, puzzle):
    await add(repo, puzzle(id="W2_Minipuzz", release_time=NOW + timedelta(days=12)))
    await add(repo, puzzle(id="W1_Logic", release_time=NOW + timedelta(days=1)))
    await add(repo, puzzle(id="W2_Logic", release_time=NOW + timedelta(days=8)))
    assert [p.id for p in await repo.get_puzzles()] == [
        "W1_Logic",
        "W2_Logic",
        "W2_Minipuzz",
    ]


async def test_get_puzzles_empty(repo):
    assert await repo.get_puzzles() == []


async def test_get_releases(repo, puzzle):
    await add(repo, puzzle(id="W1_Devilry", release_time=NOW - timedelta(hours=2)))
    await add(repo, puzzle(id="W1_Riddle", release_time=NOW - timedelta(hours=1)))
    await add(repo, puzzle(id="W1_Crossword", release_time=NOW + timedelta(days=2)))
    await add(repo, puzzle(id="W1_Jigsaw", release_time=NOW - timedelta(days=2)))
    await repo.mark_released("W1_Jigsaw")  # Simulate already out
    assert [p.id for p in await repo.get_releases()] == ["W1_Devilry", "W1_Riddle"]


async def test_mark_released(repo, puzzle):
    await add(repo, puzzle(release_time=NOW - timedelta(days=1)))
    await repo.mark_released("W1_Logic")
    p = await repo.get_puzzle("W1_Logic")
    assert p.released is True
    assert p.release_time > NOW - timedelta(minutes=1)  #  stamped the real release time


async def test_update_release(repo, puzzle):
    p = puzzle()
    await add(repo, p)
    new = NOW + timedelta(days=5)
    await repo.update_release(p.id, new)
    assert (await repo.get_puzzle(p.id)).release_time == new


async def test_delete_puzzle(repo, puzzle):
    p = puzzle()
    await add(repo, p)
    await repo.delete_puzzle(p.id)
    assert await repo.get_puzzle(p.id) is None
