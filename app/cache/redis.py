import json
import logging
from collections.abc import AsyncGenerator
from typing import Any

from redis.asyncio import Redis, from_url
from redis.exceptions import RedisError

from app.config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

redis_client: Redis | None = None
redis_enabled: bool = False


async def init_redis() -> None:
    global redis_client, redis_enabled
    client = from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        await client.ping()
    except RedisError:
        await client.aclose()
        redis_client = None
        redis_enabled = False
        raise
    redis_client = client
    redis_enabled = True


async def close_redis() -> None:
    global redis_client, redis_enabled
    if redis_client is not None:
        await redis_client.aclose()
    redis_client = None
    redis_enabled = False


async def get_redis() -> AsyncGenerator[Redis, None]:
    if redis_client is None:
        await init_redis()
    yield redis_client


def _disable_redis(reason: Exception) -> None:
    global redis_client, redis_enabled
    logger.warning("Redis unavailable; caching disabled: %s", reason)
    redis_client = None
    redis_enabled = False


async def get_json(key: str) -> Any | None:
    if not redis_enabled or redis_client is None:
        return None
    try:
        value = await redis_client.get(key)
    except (RedisError, TimeoutError, OSError) as exc:
        _disable_redis(exc)
        return None
    if value is None:
        logger.info("CACHE MISS key=%s", key)
        return None
    logger.info("CACHE HIT key=%s", key)
    return json.loads(value)


async def set_json(key: str, value: Any, expire_seconds: int = 60) -> None:
    if not redis_enabled or redis_client is None:
        return
    try:
        await redis_client.set(key, json.dumps(value, default=str), ex=expire_seconds)
    except (RedisError, TimeoutError, OSError) as exc:
        _disable_redis(exc)


async def delete_pattern(pattern: str) -> None:
    if not redis_enabled or redis_client is None:
        return
    try:
        async for key in redis_client.scan_iter(match=pattern):
            await redis_client.delete(key)
    except (RedisError, TimeoutError, OSError) as exc:
        _disable_redis(exc)


async def invalidate_user_cache(user_id: int | None = None) -> None:
    await delete_pattern("users:list:*")
    if user_id is None:
        await delete_pattern("users:detail:*")
    elif redis_enabled and redis_client is not None:
        try:
            await redis_client.delete(f"users:detail:{user_id}")
        except (RedisError, TimeoutError, OSError) as exc:
            _disable_redis(exc)
