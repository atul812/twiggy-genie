from contextlib import asynccontextmanager
from urllib.parse import urlsplit, urlunsplit, parse_qs
import aiosqlite
from .config import settings

url = settings.database_url
sqlite = url.startswith("sqlite")
if not sqlite:
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine
    parts = urlsplit(url)
    dsn = urlunsplit(("postgresql+asyncpg", parts.netloc, parts.path, "", ""))
    ssl = False if parse_qs(parts.query).get("sslmode")==["disable"] else "require"
    engine = create_async_engine(dsn, pool_pre_ping=True,pool_size=6,max_overflow=12,pool_recycle=240, connect_args={"ssl":ssl,"statement_cache_size":0})

class DB:
    def __init__(self, conn):
        self.conn = conn

    async def run(self, sql: str, **params) -> list[dict]:
        if sqlite:
            cursor = await self.conn.execute(sql,params)
            return [dict(row) for row in await cursor.fetchall()]
        result = await self.conn.execute(text(sql),params)
        return [dict(row) for row in result.mappings()] if result.returns_rows else []

    async def one(self,sql: str,**params) -> dict | None:
        return next(iter(await self.run(sql,**params)),None)

    async def lock(self,uid: str):
        if not sqlite:
            await self.run("SELECT uid FROM carts WHERE uid=:u FOR UPDATE",u=uid)

@asynccontextmanager
async def transaction(write=True):
    if sqlite:
        async with aiosqlite.connect(url.split("///",1)[1],timeout=20) as conn:
            conn.row_factory = aiosqlite.Row
            await conn.execute("PRAGMA foreign_keys=ON")
            await conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield DB(conn)
            await conn.commit()
    else:
        async with engine.begin() as conn:
            yield DB(conn)

