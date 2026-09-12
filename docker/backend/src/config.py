import os

from dotenv import load_dotenv

load_dotenv()


def _int_env(name, default):
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


class Config:
    """Application configuration loaded from environment variables."""

    DB_HOST = os.getenv("DB_HOST", "postgres-service")
    DB_NAME = os.getenv("DB_NAME", "taskdb")
    DB_USER = os.getenv("DB_USER", "admin")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_CONNECT_TIMEOUT = _int_env("DB_CONNECT_TIMEOUT", 5)
    DB_POOL_MIN = _int_env("DB_POOL_MIN", 1)
    DB_POOL_MAX = _int_env("DB_POOL_MAX", 10)

    REDIS_HOST = os.getenv("REDIS_HOST", "")
    REDIS_PORT = _int_env("REDIS_PORT", 6379)
    REDIS_CACHE_TTL = _int_env("REDIS_CACHE_TTL", 30)

    MAX_TASK_LENGTH = _int_env("MAX_TASK_LENGTH", 500)
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

    @property
    def database_dsn(self):
        return (
            f"host={self.DB_HOST} dbname={self.DB_NAME} "
            f"user={self.DB_USER} password={self.DB_PASSWORD} "
            f"port={self.DB_PORT} connect_timeout={self.DB_CONNECT_TIMEOUT}"
        )
