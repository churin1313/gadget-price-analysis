"""Batch scheduler: runs many tasks with a concurrency cap and a per-run time limit."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable

from .agent import is_active, parse_run, submit, try_cancel
from .models import (
    STATUS_ERROR,
    STATUS_NOT_STARTED,
    STATUS_TIMEOUT,
    Options,
    Result,
    Task,
)

# on_progress(done, total, running, waiting)
ProgressCallback = Callable[[int, int, int, int], None]


def run_tasks(
    client,
    tasks: Iterable[Task],
    results: dict[Task, Result],
    opts: Options,
    on_progress: ProgressCallback | None = None,
    submit_fn=None,
    sleep=time.sleep,
    clock=time.time,
) -> dict[Task, Result]:
    """Run ``tasks`` and store each outcome in ``results`` (mutated in place and returned).

    A run that doesn't answer within ``opts.per_run_min`` is abandoned (and cancelled on a
    best-effort basis) so a hung agent never blocks the queue. ``sleep``/``clock``/``submit_fn``
    are injectable for tests.
    """
    submit_fn = submit_fn or submit
    todo = list(tasks)
    total = len(todo)
    active: dict[str, Task] = {}
    started: dict[str, float] = {}
    deadline = clock() + opts.overall_min * 60

    def report() -> None:
        if on_progress:
            on_progress(total - len(todo) - len(active), total, len(active), len(todo))

    while (todo or active) and clock() < deadline:
        while todo and len(active) < opts.max_concurrent:
            task = todo.pop(0)
            try:
                queued = submit_fn(client, task, opts)
            except Exception as exc:
                results[task] = Result(STATUS_ERROR, notes=str(exc))
                continue
            run_id = getattr(queued, "run_id", None)
            if run_id is None:
                note = str(getattr(queued, "error", None) or "could not queue run")
                results[task] = Result(STATUS_ERROR, notes=note)
            else:
                active[run_id] = task
                started[run_id] = clock()
            sleep(opts.submit_pause)

        for run_id in list(active):
            task = active[run_id]
            try:
                run = client.runs.get(run_id)
            except Exception:
                continue
            if not is_active(run):
                results[task] = parse_run(run, run_id)
                del active[run_id]
            elif clock() - started[run_id] > opts.per_run_min * 60:
                results[task] = Result(
                    STATUS_TIMEOUT, notes=f"no answer after {opts.per_run_min:g} min", run_id=run_id
                )
                try_cancel(client, run_id)
                del active[run_id]

        report()
        if todo or active:
            sleep(opts.poll_seconds)

    # Overall deadline reached: record whatever is left.
    for run_id, task in active.items():
        results[task] = Result(STATUS_TIMEOUT, notes="overall time limit reached", run_id=run_id)
        try_cancel(client, run_id)
    active.clear()
    for task in todo:
        results[task] = Result(STATUS_NOT_STARTED, notes="overall time limit reached")
    todo.clear()
    report()
    return results
