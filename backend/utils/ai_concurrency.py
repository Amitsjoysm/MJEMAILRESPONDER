"""AI Concurrency Manager - Rate limiting for LLM API calls"""
import asyncio
import logging
from typing import Dict, Any, Callable
from collections import defaultdict

logger = logging.getLogger(__name__)


class AIConcurrencyManager:
    """Manages concurrent AI/LLM API calls with per-user limits"""

    def __init__(self, max_concurrent: int = 5, per_user_limit: int = 2):
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._user_semaphores: Dict[str, asyncio.Semaphore] = {}
        self._per_user_limit = per_user_limit
        self._max_concurrent = max_concurrent
        self._active_calls = 0
        self._total_calls = 0
        self._total_errors = 0
        self._total_retries = 0

    def _get_user_semaphore(self, user_id: str) -> asyncio.Semaphore:
        """Get or create per-user semaphore"""
        if user_id not in self._user_semaphores:
            self._user_semaphores[user_id] = asyncio.Semaphore(self._per_user_limit)
        return self._user_semaphores[user_id]

    async def execute(self, user_id: str, func: Callable, max_retries: int = 2):
        """Execute an AI call with concurrency control"""
        user_sem = self._get_user_semaphore(user_id)

        async with self._semaphore:
            async with user_sem:
                self._active_calls += 1
                self._total_calls += 1
                retries = 0
                try:
                    while retries <= max_retries:
                        try:
                            result = await func()
                            return result
                        except Exception as e:
                            retries += 1
                            self._total_retries += 1
                            if retries > max_retries:
                                self._total_errors += 1
                                raise
                            logger.warning(f"AI call retry {retries}/{max_retries} for user {user_id}: {e}")
                            await asyncio.sleep(1 * retries)
                finally:
                    self._active_calls = max(0, self._active_calls - 1)

    def get_stats(self) -> Dict[str, Any]:
        """Get concurrency stats"""
        return {
            "active_calls": self._active_calls,
            "total_calls": self._total_calls,
            "total_errors": self._total_errors,
            "total_retries": self._total_retries,
            "max_concurrent": self._max_concurrent,
            "per_user_limit": self._per_user_limit,
        }


# Global AI concurrency manager
ai_concurrency = AIConcurrencyManager()
