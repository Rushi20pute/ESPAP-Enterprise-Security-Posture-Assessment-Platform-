import time
from typing import Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.status import HTTP_429_TOO_MANY_REQUESTS

from app.config import settings

_redis = None
_redis_available = False


def _get_redis():
    global _redis, _redis_available
    if _redis_available:
        return _redis
    if _redis is None:
        try:
            import redis.asyncio as aioredis
            _redis = aioredis.from_url(
                settings.REDIS_URL,
                socket_connect_timeout=1,
                socket_timeout=1,
                decode_responses=True,
            )
            _redis_available = True
        except Exception:
            _redis_available = False
    return _redis if _redis_available else None


class RateLimiter:
    def __init__(self, requests: int, period: int):
        self.requests = requests
        self.period = period

    async def is_rate_limited(self, key: str) -> bool:
        r = _get_redis()
        if r is None:
            return False
        try:
            now = time.time()
            window_start = now - self.period
            pipe = r.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zcard(key)
            pipe.zadd(key, {str(now): now})
            pipe.expire(key, self.period)
            _, count, _, _ = await pipe.execute()
            return count >= self.requests
        except Exception:
            return False


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests: int = 100, period: int = 60):
        super().__init__(app)
        self.limiter = RateLimiter(requests, period)

    async def dispatch(self, request: Request, call_next):
        key = f"ratelimit:{request.client.host}:{request.url.path}"
        if await self.limiter.is_rate_limited(key):
            return Response(
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                content='{"detail": "Rate limit exceeded"}',
                media_type="application/json",
            )
        return await call_next(request)
