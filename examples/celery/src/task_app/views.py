from celery.result import AsyncResult
from flask import Blueprint
from flask import request

from . import tasks

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def _extract_timing(value: object) -> dict[str, object] | None:
    """Extract timing metadata from a task result if present."""
    if not isinstance(value, dict):
        return None
    timing_keys = {"started_at", "finished_at", "duration"}
    timing = {k: value[k] for k in timing_keys if k in value}
    return timing if timing else None


@bp.get("/result/<id>")
def result(id: str) -> dict[str, object]:
    result = AsyncResult(id)
    ready = result.ready()
    value = result.get() if ready else result.result
    response: dict[str, object] = {
        "ready": ready,
        "successful": result.successful() if ready else None,
        "value": value,
    }
    if ready and (timing := _extract_timing(value)):
        response["timing"] = timing
    return response


@bp.post("/add")
def add() -> dict[str, object]:
    a = request.form.get("a", type=int)
    b = request.form.get("b", type=int)
    result = tasks.add.delay(a, b)
    return {"result_id": result.id}


@bp.post("/block")
def block() -> dict[str, object]:
    result = tasks.block.delay()
    return {"result_id": result.id}


@bp.post("/process")
def process() -> dict[str, object]:
    result = tasks.process.delay(total=request.form.get("total", type=int))
    return {"result_id": result.id}
