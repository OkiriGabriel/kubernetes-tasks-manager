import json
import logging

from config import Config

logger = logging.getLogger(__name__)
config = Config()

TASKS_CACHE_KEY = "tasks:all"
_client = None
_disabled = False


def _get_client():
    global _client, _disabled
    if _disabled:
        return None
    if not config.REDIS_HOST:
        _disabled = True
        return None
    if _client is not None:
        return _client
    try:
        import redis

        client = redis.Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            socket_connect_timeout=1,
            socket_timeout=1,
            decode_responses=True,
        )
        client.ping()
        _client = client
        logger.info("Redis cache enabled at %s:%s", config.REDIS_HOST, config.REDIS_PORT)
        return _client
    except Exception as exc:
        logger.warning("Redis unavailable, continuing without cache: %s", exc)
        _disabled = True
        return None


def get_cached_tasks():
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(TASKS_CACHE_KEY)
        if raw:
            return json.loads(raw)
    except Exception as exc:
        logger.warning("Failed to read task cache: %s", exc)
    return None


def set_cached_tasks(tasks):
    client = _get_client()
    if client is None:
        return
    try:
        client.setex(TASKS_CACHE_KEY, config.REDIS_CACHE_TTL, json.dumps(tasks))
    except Exception as exc:
        logger.warning("Failed to write task cache: %s", exc)


def invalidate_tasks():
    client = _get_client()
    if client is None:
        return
    try:
        client.delete(TASKS_CACHE_KEY)
    except Exception as exc:
        logger.warning("Failed to invalidate task cache: %s", exc)
