"""Redis-backed rate limiter for API request throttling"""
import redis
import logging
import time
from typing import Optional

from config import config

logger = logging.getLogger(__name__)


class RedisRateLimiter:
    """Rate limiter using Redis for distributed rate limiting"""

    def __init__(self):
        self._redis: Optional[redis.Redis] = None
        self._connect()

    def _connect(self):
        """Connect to Redis"""
        try:
            self._redis = redis.from_url(config.REDIS_URL, decode_responses=True)
            self._redis.ping()
            logger.info("Redis rate limiter connected")
        except Exception as e:
            logger.warning(f"Redis not available for rate limiting, falling back to pass-through: {e}")
            self._redis = None

    def check_rate_limit(self, key: str, limit: int = 100, window: int = 60) -> bool:
        """
        Check if request is within rate limit.
        Returns True if allowed, False if rate limited.
        """
        if self._redis is None:
            return True  # Pass-through if Redis not available

        try:
            pipe = self._redis.pipeline()
            now = time.time()
            window_key = f"ratelimit:{key}:{int(now // window)}"

            pipe.incr(window_key)
            pipe.expire(window_key, window + 1)
            results = pipe.execute()

            current_count = results[0]
            return current_count <= limit
        except Exception as e:
            logger.warning(f"Rate limit check failed: {e}")
            return True  # Allow on error


# Global rate limiter instance
redis_rate_limiter = RedisRateLimiter()
