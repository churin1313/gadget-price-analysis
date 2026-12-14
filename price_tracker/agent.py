"""Everything that talks to TinyFish: the answer schema, the instructions, and run parsing."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import quote_plus

from .config import SITES
from .models import STATUS_EMPTY, STATUS_FAILED, STATUS_OK, Options, Result, Task

ACTIVE_WORDS = ("PENDING", "RUNNING", "QUEUED", "STARTED")

# The structure each agent must return.
SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean"},
        "offers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "price": {"type": "number"},
                    "mrp": {"type": "number"},
                    "configuration": {"type": "string"},
                    "in_stock": {"type": "boolean"},
                    "url": {"type": "string"},
                },
                "required": ["title", "price"],
            },
        },
        "notes": {"type": "string"},
    },
    "required": ["found", "offers"],
}

FAST_MODE_SUFFIX = (
    " Work quickly: use at most about 15 actions and open no more than 2 product pages. "
    "If you cannot find a matching listing within that budget, stop and return found=false "
    "with a short reason."
)


def make_client(api_key: str | None = None):
    """Create a TinyFish client (reads TINYFISH_API_KEY if no key is passed)."""
    from tinyfish import TinyFish

    if api_key:
        os.environ["TINYFISH_API_KEY"] = api_key
    return TinyFish()


def start_url(task: Task) -> str:
    return SITES[task.site].format(q=quote_plus(task.product))


def make_goal(task: Task, opts: Options) -> str:
    spec = "CPU, RAM and storage" if task.category == "Laptops" else "storage size and colour"
    goal = (
        f"You are on {task.site}. Find the {task.product} on this site only. "
        f"If the page is not a results page, use the site's own search box to search for '{task.product}'. "
        f"Collect up to {opts.max_per_site} listing(s) of the exact {task.product} (NEW, sold by the site or "
        "an official seller; ignore cases, covers, chargers, other accessories, used or refurbished items, "
        "and different models). For each, give the current selling price in Indian rupees as a plain number "
        "(the price you would pay now, not the MRP/strike-through price; put the MRP separately if shown), "
        f"the {spec}, stock status and the listing URL. Do not guess or invent prices. If the exact model "
        "is not listed or not available, set found to false and say why in notes."
    )
    return goal + FAST_MODE_SUFFIX if opts.fast_mode else goal


def submit(client, task: Task, opts: Options):
    """Queue one agent run and return TinyFish's queue response (has ``run_id`` / ``error``)."""
    from tinyfish import BrowserProfile, ProxyConfig

    profile = BrowserProfile.STEALTH if opts.stealth else BrowserProfile.LITE
    return client.agent.queue(
        goal=make_goal(task, opts),
        url=start_url(task),
        browser_profile=profile,
        proxy_config=ProxyConfig(enabled=True, country_code=opts.country),
        output_schema=SCHEMA,
    )


def status_name(run) -> str:
    status = getattr(run, "status", "")
    return str(getattr(status, "value", status)).upper()


def is_active(run) -> bool:
    name = status_name(run)
    return any(word in name for word in ACTIVE_WORDS)


def parse_run(run, run_id: str | None = None) -> Result:
    """Turn a finished TinyFish run into a Result."""
    result = getattr(run, "result", None) or {}
    offers = [o for o in (result.get("offers") or []) if o.get("price") is not None]
    name = status_name(run)
    if name.endswith("COMPLETED") and result.get("found") and offers:
        return Result(STATUS_OK, offers, result.get("notes", "") or "", run_id)
    error = getattr(run, "error", None)
    note = result.get("notes") or getattr(error, "message", None) or "no matching listing"
    status = STATUS_FAILED if name.endswith("FAILED") else STATUS_EMPTY
    return Result(status, [], note, run_id)


def try_cancel(client, run_id: str) -> None:
    """Best effort: ask TinyFish to stop a run we gave up on, so it stops using credits."""
    try:
        cancel = getattr(client.runs, "cancel", None)
        if cancel:
            cancel(run_id)
    except Exception:
        pass
