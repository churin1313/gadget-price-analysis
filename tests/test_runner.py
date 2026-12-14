from types import SimpleNamespace as NS

from price_tracker.models import (
    STATUS_ERROR,
    STATUS_NOT_STARTED,
    STATUS_OK,
    STATUS_TIMEOUT,
    Options,
    Task,
)
from price_tracker.runner import run_tasks


class FakeTime:
    def __init__(self):
        self.now = 0.0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FakeRuns:
    """Runs whose id contains 'hang' never finish; the rest complete immediately."""

    def __init__(self):
        self.cancelled = []

    def get(self, run_id):
        if "hang" in run_id:
            return NS(status="RUNNING", result=None, error=None)
        return NS(status="COMPLETED", error=None,
                  result={"found": True, "offers": [{"title": "t", "price": 100}]})

    def cancel(self, run_id):
        self.cancelled.append(run_id)


def make_client():
    return NS(runs=FakeRuns())


def fake_submit(client, task, opts):
    if task.product == "unqueueable":
        return NS(run_id=None, error="quota")
    return NS(run_id=f"{task.product}-{task.site}", error=None)


def go(tasks, opts):
    ft, client, results, progress = FakeTime(), make_client(), {}, []
    run_tasks(client, tasks, results, opts, on_progress=lambda *a: progress.append(a),
              submit_fn=fake_submit, sleep=ft.sleep, clock=ft.clock)
    return results, client, progress


def test_all_complete():
    tasks = [Task("Phones", "a", "Croma"), Task("Phones", "b", "Croma")]
    results, _, progress = go(tasks, Options())
    assert all(r.status == STATUS_OK for r in results.values())
    assert progress[-1] == (2, 2, 0, 0)


def test_hung_run_times_out_and_is_cancelled():
    tasks = [Task("Phones", "hang", "Croma"), Task("Phones", "fine", "Croma")]
    results, client, _ = go(tasks, Options(per_run_min=1))
    assert results[tasks[0]].status == STATUS_TIMEOUT
    assert results[tasks[1]].status == STATUS_OK
    assert client.runs.cancelled == ["hang-Croma"]


def test_queue_failure_recorded_as_error():
    task = Task("Phones", "unqueueable", "Croma")
    results, _, _ = go([task], Options())
    assert results[task].status == STATUS_ERROR and "quota" in results[task].notes


def test_overall_limit_leaves_unstarted():
    tasks = [Task("Phones", "hang", "Croma"), Task("Phones", "later", "Croma")]
    results, _, _ = go(tasks, Options(max_concurrent=1, per_run_min=30, overall_min=1))
    assert results[tasks[0]].status == STATUS_TIMEOUT
    assert results[tasks[1]].status == STATUS_NOT_STARTED
