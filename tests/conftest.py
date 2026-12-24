import os

os.environ.setdefault("DISCORD_TOKEN", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://test")
os.environ.setdefault("CHANNEL_ID", "1")
os.environ.setdefault("REMINDER_CHANNEL", "2")

from pathlib import Path

import psycopg
import pytest
import pytest_asyncio
from testcontainers.community.postgres import PostgresContainer

from src import comp as comp_module
from src.db import Database

SCHEMA = Path("src/db/schema.sql")


@pytest.fixture(autouse=True)
def isolate_comp(monkeypatch, tmp_path):
    monkeypatch.setattr(comp_module, "COMP_PATH", tmp_path / "comp.json")
    comp_module.Comp._instance = None
    yield
    comp_module.Comp._instance = None


@pytest.fixture(scope="session")
def pg_url():
    with PostgresContainer("postgres:18") as pg:  # Create fake container for testing
        url = pg.get_connection_url().replace("+psycopg2", "")
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(SCHEMA.read_text())
        yield url


@pytest_asyncio.fixture
async def clean_db(pg_url):
    database = Database(pg_url)
    await database.open()
    await database.execute("TRUNCATE Puzzles CASCADE")
    await database.execute("TRUNCATE Players CASCADE")
    await database.execute("TRUNCATE Submissions CASCADE")
    yield database
    await database.close()
