from datetime import date, datetime
from unittest.mock import AsyncMock, MagicMock, create_autospec

import pytest

from src.cogs.admin import Admin
from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import TZ

FUTURE = datetime(2999, 12, 25, tzinfo=TZ)
PAST = datetime(2020, 1, 1, tzinfo=TZ)
VIEWS = (
    "CompConfirm",
    "CompDetails",
    "MessageConfirm",
    "PuzzlePagesView",
    "RescheduleConfirm",
    "RescheduleModal",
    "TextConfirm",
)


@pytest.fixture(autouse=True)
def views(monkeypatch):
    """Replace every Discord view with a mock, so no test hangs on prompts."""
    mocks = {}
    for name in VIEWS:
        mocks[name] = MagicMock()
        monkeypatch.setattr(f"src.cogs.admin.{name}", mocks[name])
    return mocks


@pytest.fixture
def admin():
    a = Admin(MagicMock())
    a.comp = MagicMock(is_setup=True, weeks=10)
    a.comp.week.return_value = 1
    a.comp.week_error.return_value = None
    a.comp.release_datetime.return_value = FUTURE

    a.puzzles = create_autospec(PuzzleRepo, instance=True)
    a.puzzles.get_puzzle.return_value = None
    a.puzzles.add_puzzle.return_value = True
    return a


def confirm_with(views, name, answer: bool):
    views[name].return_value.prompt = AsyncMock(return_value=answer)


# ---------- start comp ----------
async def test_start_comp_already_running(admin, interaction, views):
    admin.comp.is_setup = True
    await Admin.start_comp.callback(admin, interaction(), "T3", "21/12")
    views["CompConfirm"].assert_not_called()
    admin.comp.start.assert_not_called()


@pytest.mark.parametrize("date_text", ["notadate", "25/12"])  # invalid, not Monday
async def test_start_comp_bad_date(admin, interaction, date_text, views):
    admin.comp.is_setup = False
    i = interaction()
    await Admin.start_comp.callback(admin, i, "T3", date_text)
    i.response.send_message.assert_awaited_once()
    views["CompConfirm"].assert_not_called()
    admin.comp.start.assert_not_called()


async def test_start_comp_declined(admin, interaction, views):
    admin.comp.is_setup = False
    confirm_with(views, "CompConfirm", False)
    await Admin.start_comp.callback(admin, interaction(), "T3", "21/12")
    admin.comp.start.assert_not_called()


async def test_start_comp_success(admin, interaction, views):
    admin.comp.is_setup = False
    admin.comp.start.return_value = True
    confirm_with(views, "CompConfirm", True)
    await Admin.start_comp.callback(admin, interaction(), "T3", "21/12")
    admin.comp.start.assert_called_once_with("T3", date(2026, 12, 21))


# ---------- end comp ----------
async def test_end_comp_no_comp(admin, interaction, views):
    admin.comp.is_setup = False
    await Admin.end_comp.callback(admin, interaction())
    views["TextConfirm"].assert_not_called()
    admin.comp.end.assert_not_called()


async def test_end_comp_declined(admin, interaction, views):
    confirm_with(views, "TextConfirm", False)
    await Admin.end_comp.callback(admin, interaction())
    admin.comp.end.assert_not_called()


async def test_end_comp_success(admin, interaction, views):
    confirm_with(views, "TextConfirm", True)
    await Admin.end_comp.callback(admin, interaction())
    admin.comp.end.assert_called_once()


# ---------- add puzzle ----------
async def add(admin, i, week=1, type="Logic"):
    await Admin.add_puzzle.callback(admin, i, week, type, "url", "ans", "writer")


async def test_add_bad_week(admin, interaction):
    admin.comp.week_error.return_value = "Bad week!"
    await add(admin, interaction())
    admin.puzzles.add_puzzle.assert_not_awaited()


async def test_add_unknown_type(admin, interaction):
    admin.comp.release_datetime.return_value = None
    await add(admin, interaction())
    admin.puzzles.add_puzzle.assert_not_awaited()


async def test_add_already_exists(admin, interaction):
    admin.puzzles.get_puzzle.return_value = MagicMock()
    await add(admin, interaction())
    admin.puzzles.add_puzzle.assert_not_awaited()


async def test_add_success(admin, interaction):
    await add(admin, interaction())
    admin.puzzles.add_puzzle.assert_awaited_once_with(
        "W1_Logic", "url", "ans", "writer", None, FUTURE
    )


# ---------- delete puzzle ----------
async def delete(admin, i, week=1, type="Logic"):
    await Admin.delete_puzzle.callback(admin, i, week, type)


async def test_delete_bad_week(admin, interaction):
    admin.comp.week_error.return_value = "Bad week!"
    await delete(admin, interaction())
    admin.puzzles.delete_puzzle.assert_not_awaited()


async def test_delete_missing(admin, interaction):
    await delete(admin, interaction())  # get_puzzle couldn't find anything
    admin.puzzles.delete_puzzle.assert_not_awaited()


async def test_delete_refuses_released_puzzle(admin, interaction):
    admin.puzzles.get_puzzle.return_value = MagicMock(released=True)
    await delete(admin, interaction())
    admin.puzzles.delete_puzzle.assert_not_awaited()


async def test_delete_success(admin, interaction):
    admin.puzzles.get_puzzle.return_value = MagicMock(released=False)
    await delete(admin, interaction())
    admin.puzzles.delete_puzzle.assert_awaited_once_with("W1_Logic")


# ---------- list puzzle ----------
async def test_list_empty(admin, interaction, views):
    admin.puzzles.get_puzzles.return_value = []
    await Admin.list_puzzles.callback(admin, interaction())
    views["PuzzlePagesView"].assert_not_called()


async def test_list_view(admin, interaction, views):
    admin.puzzles.get_puzzles.return_value = [MagicMock()]
    i = interaction()
    await Admin.list_puzzles.callback(admin, i)
    i.followup.send.assert_awaited_once_with(view=views["PuzzlePagesView"].return_value)


# ---------- reschedule puzzle ----------
async def resched(admin, i, week=1, type="Logic"):
    await Admin.reschedule_puzzle.callback(admin, i, week, type)


async def test_reschedule_bad_week(admin, interaction):
    admin.comp.week_error.return_value = "Bad week!"
    await resched(admin, interaction())
    admin.puzzles.update_release.assert_not_awaited()


async def test_reschedule_missing(admin, interaction):
    await resched(admin, interaction())  # get_puzzle couldn't find anything
    admin.puzzles.update_release.assert_not_awaited()


async def test_reschedule_refuses_released_puzzle(admin, interaction):
    admin.puzzles.get_puzzle.return_value = MagicMock(released=True)
    await resched(admin, interaction())
    admin.puzzles.update_release.assert_not_awaited()


# TODO
# async def test_reschedule_rejects_bad_time(admin_mock):
#     admin.puzzles.get_puzzle.return_value = MagicMock(release_time=FUTURE)
#     puzzle = MagicMock(id="W1_Logic", release_time=FUTURE)
