import asyncio
from functools import wraps


# general local async concurrency controller
class AsyncConcurrencyController:

    def __init__(self, max_concurrent:int):
        self._max_concurrent = max_concurrent
        self._semaphore: asyncio.Semaphore | None = None

    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self._max_concurrent)
        return self._semaphore

    def limit_concurrency(self, func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            async with self._get_semaphore():
                return await func(*args, **kwargs)

        return wrapper