from psycopg_pool import AsyncConnectionPool

from src.config import config

DATABASE_URL = config["DATABASE_URL"]

class Database:
    def __init__(self):
        self.pool = AsyncConnectionPool(
            conninfo=DATABASE_URL,
            open=False
        )

    async def open(self):
        await self.pool.open()

    async def close(self):
        await self.pool.close()