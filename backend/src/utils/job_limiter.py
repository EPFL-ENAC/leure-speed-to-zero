"""Run slow sync work without blocking the other requests."""

from asyncio import Future, get_running_loop, shield
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

T = TypeVar("T")


class TooManyJobs(Exception):
    """The waiting line is full."""


class JobLimiter:
    """Runs jobs in a thread, a few at a time, with a waiting line.

    The site is public with no login, so this is what protects the CPU and the
    memory of the pod when many people (or a script) call the model.

    Two calls with the same function and arguments at the same time share one
    job. So a class that opens the site together does not fill the line.
    """

    def __init__(self, max_running: int, max_waiting: int):
        self._threads = ThreadPoolExecutor(max_running, "model")
        self._max_jobs = max_running + max_waiting
        self._jobs: dict[tuple, Future] = {}

    async def run(self, func: Callable[..., T], *args) -> T:
        key = (func, args)
        job = self._jobs.get(key)
        if job is None:
            if len(self._jobs) >= self._max_jobs:
                raise TooManyJobs
            job = get_running_loop().run_in_executor(self._threads, func, *args)
            self._jobs[key] = job
            job.add_done_callback(lambda _: self._jobs.pop(key))
        # A visitor who leaves must not stop the job for the others
        return await shield(job)
