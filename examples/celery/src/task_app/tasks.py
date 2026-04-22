import time
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from functools import wraps
from typing import Any
from typing import Callable
from typing import TypeVar

from celery import shared_task
from celery import Task

T = TypeVar("T")


def with_timing(func: Callable[..., T]) -> Callable[..., dict[str, Any]]:
    """Decorator that wraps a task function to track execution timing.

    The original return value is stored under the ``"result"`` key, and
    additional timing metadata is added to the returned dict.  Timing
    values are returned as native ``datetime`` and ``timedelta`` objects
    so that Flask's JSON provider can serialize them in its standard
    format.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        started_at = datetime.now(timezone.utc)
        result = func(*args, **kwargs)
        finished_at = datetime.now(timezone.utc)
        duration = finished_at - started_at
        return {
            "result": result,
            "started_at": started_at,
            "finished_at": finished_at,
            "duration": duration,
        }

    return wrapper


@shared_task(ignore_result=False)
@with_timing
def add(a: int, b: int) -> int:
    return a + b


@shared_task()
@with_timing
def block() -> None:
    time.sleep(5)


@shared_task(bind=True, ignore_result=False)
def process(self: Task, total: int) -> object:
    started_at = datetime.now(timezone.utc)
    for i in range(total):
        elapsed = datetime.now(timezone.utc) - started_at
        self.update_state(
            state="PROGRESS",
            meta={
                "current": i + 1,
                "total": total,
                "elapsed": elapsed,
            },
        )
        time.sleep(1)

    finished_at = datetime.now(timezone.utc)
    duration = finished_at - started_at
    return {
        "current": total,
        "total": total,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration": duration,
    }
