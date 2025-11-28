from contextlib import asynccontextmanager
from os import environ
from typing import AsyncIterator

import asyncpg
from loguru import logger
from starlette.types import ASGIApp


DATABASE_URL = environ['DATABASE_URL']

@asynccontextmanager
async def lifespan(app: ASGIApp) -> AsyncIterator[None]:
    # app.state is where the connection pool is created, which can be accessed later inside views.
    # This is only run once during app startup.
    app.state.pool = await asyncpg.create_pool(
        dsn=DATABASE_URL,
        min_size=1,
        max_size=10,
    )
    try:
        await init_db(app.state.pool)
        # This is where the app runs all the URL route functions.
        yield
    finally:
        # This is run once when the app is shut down.
        try:
            await app.state.pool.close()
        except Exception as e:
            logger.error(f"Error closing database connection pool: {e}")
            raise


doctors_table = """
CREATE TABLE IF NOT EXISTS doctors (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    surname VARCHAR(100) NOT NULL,
    speciality VARCHAR(100) NOT NULL,
    license_number VARCHAR(100) NOT NULL

);
"""

async def init_db(pool: asyncpg.Pool) -> None:
    try:
        async with pool.acquire() as conn:
            await conn.execute(doctors_table)
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise