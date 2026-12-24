from pathlib import Path

import psycopg
import pytest
import pytest_asyncio
from testcontainers.community.postgres import PostgresContainer

from src.db import Database

SCHEMA = Path("src/db/schema.sql")

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def pg_url():
    with PostgresContainer("postgres:18") as pg:  # Create fake container for testing
        url = pg.get_connection_url().replace("+psycopg2", "")
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(SCHEMA.read_text())
        yield url


@pytest_asyncio.fixture
async def db(pg_url):
    database = Database(pg_url)
    await database.open()
    await database.execute("TRUNCATE Puzzles CASCADE")
    await database.execute("TRUNCATE Players CASCADE")
    await database.execute("TRUNCATE Submissions CASCADE")
    yield database
    await database.close()
