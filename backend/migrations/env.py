import asyncio
from alembic import context
from backend.app.core.db import sqlite, url
from sqlalchemy.ext.asyncio import create_async_engine

def migrate(connection):
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()

async def run():
    if sqlite:
        engine=create_async_engine(url.replace("sqlite:","sqlite+aiosqlite:"))
    else:
        from backend.app.core.db import engine
    async with engine.connect() as connection:
        await connection.run_sync(migrate)
    await engine.dispose()

asyncio.run(run())
