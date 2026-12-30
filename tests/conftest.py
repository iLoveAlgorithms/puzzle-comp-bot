import os

os.environ.setdefault("DISCORD_TOKEN", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://test")
os.environ.setdefault("CHANNEL_ID", "1")
os.environ.setdefault("REMINDER_CHANNEL", "2")
os.environ.setdefault("EXEC_ROLE", "Exec")


from dataclasses import replace
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
import time_machine

from src import comp as comp_module
from src.repos.puzzle import Puzzle
from src.utils.timeutil import TZ
from tests.constants import FUTURE


@pytest.fixture(autouse=True)
def isolate_comp(monkeypatch, tmp_path):
    monkeypatch.setattr(comp_module, "COMP_PATH", tmp_path / "comp.json")
    comp_module.Comp._instance = None
    yield
    comp_module.Comp._instance = None


@pytest.fixture(autouse=True)
def _clock():
    # A week before the comp, so every release is in the future
    with time_machine.travel(datetime(2026, 12, 14, 12, tzinfo=TZ), tick=False):
        yield


@pytest.fixture
def interaction():
    def _create(done=False):
        i = MagicMock()
        i.response.is_done.return_value = done
        i.response.send_message = AsyncMock()
        i.response.send_modal = AsyncMock()
        i.response.defer = AsyncMock()
        i.followup.send = AsyncMock()
        return i

    return _create


@pytest.fixture
def puzzle():
    def _create(**overrides):
        default = Puzzle(
            id="W1_Logic",
            url="https://x/i.png",
            answer="forty-two",
            writer="John Doe",
            link=None,
            release_time=FUTURE,
            released=False,
        )
        return replace(default, **overrides)

    return _create
