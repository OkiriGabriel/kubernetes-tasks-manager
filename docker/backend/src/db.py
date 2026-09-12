import logging
import time
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from config import Config

logger = logging.getLogger(__name__)
config = Config()

_pool = None

INIT_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS tasks (
        id SERIAL PRIMARY KEY,
        text VARCHAR(500) NOT NULL,
        completed BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_tasks_completed ON tasks(completed)",
    "CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at)",
)


def wait_for_db(retries=30, delay=2):
    """Block until PostgreSQL accepts connections."""
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            with psycopg.connect(config.database_dsn) as conn:
                conn.execute("SELECT 1")
            logger.info("Database is reachable")
            return
        except psycopg.Error as exc:
            last_error = exc
            logger.warning(
                "Waiting for database (%s/%s): %s", attempt, retries, exc
            )
            time.sleep(delay)
    raise RuntimeError(f"Database not reachable after {retries} attempts: {last_error}")


def init_pool():
    """Create a process-local connection pool."""
    global _pool
    if _pool is not None:
        return _pool
    _pool = ConnectionPool(
        conninfo=config.database_dsn,
        min_size=config.DB_POOL_MIN,
        max_size=config.DB_POOL_MAX,
        timeout=10,
        open=True,
    )
    logger.info("Database connection pool created")
    return _pool


def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def get_cursor():
    """Borrow a pooled connection. Successful blocks are committed."""
    pool = init_pool()
    with pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            yield cursor


def init_db():
    """Create tables and indexes if they do not exist."""
    with get_cursor() as cursor:
        for statement in INIT_STATEMENTS:
            cursor.execute(statement)
    logger.info("Database schema is ready")


def ping_db():
    with get_cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
