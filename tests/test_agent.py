from types import SimpleNamespace as NS

from price_tracker.agent import is_active, make_goal, parse_run, start_url
from price_tracker.models import (
    STATUS_EMPTY,
    STATUS_FAILED,
    STATUS_OK,
    Options,
    Task,
)


def fake_run(status, result=None, error=None):
    return NS(status=status, result=result, error=error)


def test_parse_ok_keeps_only_priced_offers():
    run = fake_run("COMPLETED", {"found": True, "offers": [
        {"title": "A", "price": 100}, {"title": "no price"}]})
    res = parse_run(run, "r1")
    assert res.status == STATUS_OK
    assert len(res.offers) == 1 and res.run_id == "r1"


def test_parse_enum_style_status():
    status = NS(value="COMPLETED")
    res = parse_run(fake_run(status, {"found": True, "offers": [{"title": "A", "price": 5}]}))
    assert res.status == STATUS_OK


def test_parse_not_listed_is_empty_with_reason():
    run = fake_run("COMPLETED", {"found": False, "offers": [], "notes": "not sold in India"})
    res = parse_run(run)
    assert res.status == STATUS_EMPTY and "not sold" in res.notes


def test_parse_failed():
    res = parse_run(fake_run("FAILED", None, NS(message="blocked")))
    assert res.status == STATUS_FAILED and res.notes == "blocked"


def test_is_active():
    assert is_active(fake_run("RUNNING"))
    assert is_active(fake_run("PENDING"))
    assert not is_active(fake_run("COMPLETED"))
    assert not is_active(fake_run("CANCELLED"))


def test_goal_mentions_site_product_and_spec():
    goal = make_goal(Task("Laptops", "Dell XPS 13", "Croma"), Options(max_per_site=2))
    assert "Croma" in goal and "Dell XPS 13" in goal and "CPU, RAM and storage" in goal
    assert "up to 2 listing" in goal


def test_fast_mode_toggles_action_cap():
    task = Task("Phones", "iPhone 17", "Flipkart")
    assert "15 actions" in make_goal(task, Options(fast_mode=True))
    assert "15 actions" not in make_goal(task, Options(fast_mode=False))


def test_start_url_is_encoded():
    assert "iPhone+17" in start_url(Task("Phones", "iPhone 17", "Amazon.in"))
