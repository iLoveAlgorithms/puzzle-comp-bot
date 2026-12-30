from psycopg_pool import AsyncConnectionPool

from src.config import config

DATABASE_URL = config["DATABASE_URL"]


class Database:
    """Thin wrapper over psycopg connection pool."""

    def __init__(self, url: str = DATABASE_URL):
        self.pool = AsyncConnectionPool(conninfo=url, open=False)

    async def open(self):
        await self.pool.open()

    async def close(self):
        await self.pool.close()

    async def record(self, query, *values):
        async with self.pool.connection() as conn:
            cur = await conn.execute(query, values)
            return await cur.fetchone()

    async def records(self, query, *values):
        async with self.pool.connection() as conn:
            cur = await conn.execute(query, values)
            return await cur.fetchall()

    # async def field(self, query, *values):
    #     row = await self.record(query, *values)
    #     return row[0] if row else None

    # async def column(self, query, *values):
    #     rows = await self.records(query, *values)
    #     return [row[0] for row in rows]

    async def execute(self, query, *values):
        async with self.pool.connection() as conn:
            await conn.execute(query, values)

    # async def multiexec(self, query, valueset):
    #     async with self.pool.connection() as conn:
    #         async with conn.cursor() as cur:
    #             await cur.executemany(query, valueset)
