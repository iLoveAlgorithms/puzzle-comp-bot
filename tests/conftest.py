import os

os.environ.setdefault("DISCORD_TOKEN", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://test")
os.environ.setdefault("CHANNEL_ID", "1")
os.environ.setdefault("REMINDER_CHANNEL", "2")

import pytest

from src import comp as comp_module


@pytest.fixture(autouse=True)
def isolate_comp(monkeypatch, tmp_path):
    monkeypatch.setattr(comp_module, "COMP_PATH", tmp_path / "comp.json")
    comp_module.Comp._instance = None
    yield
    comp_module.Comp._instance = None


@pytest.fixture
def freeze(monkeypatch):
    def _freeze(dt):
        monkeypatch.setattr(comp_module, "now", lambda: dt)

    return _freeze
