import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

import structlog

logger = structlog.get_logger()

T = TypeVar("T")

# Shared executor for CPU-bound work — benefits from Python 3.14 free-threading
_executor = ThreadPoolExecutor(max_workers=8)


def get_executor() -> ThreadPoolExecutor:
    return _executor


async def run_in_thread(func: Callable[..., T], *args: object) -> T:
    """Run a synchronous CPU-bound function in the thread pool.

    With Python 3.14's free-threaded mode (no GIL), threads truly
    run in parallel for CPU-bound work like PDF parsing, chunking,
    and sparse vector encoding.
    """
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_executor, func, *args)


async def run_parallel_in_threads[T](func: Callable[..., T], items: list[object]) -> list[T]:
    """Run a function on each item in parallel using the thread pool.

    Uses asyncio.TaskGroup for structured concurrency — if any task
    fails, all others are cancelled.
    """
    loop = asyncio.get_running_loop()
    results: list[T] = []

    async with asyncio.TaskGroup() as tg:
        tasks = [
            tg.create_task(loop.run_in_executor(_executor, func, item))
            for item in items
        ]

    results = [task.result() for task in tasks]
    return results


def shutdown_executor() -> None:
    _executor.shutdown(wait=True)
    logger.info("thread_pool_executor_shutdown")
