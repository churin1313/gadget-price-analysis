"""Plain data types shared by the rest of the package."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, NamedTuple


class Task(NamedTuple):
    """One check: look for ``product`` on ``site``."""

    category: str
    product: str
    site: str


STATUS_OK = "ok"                    # a matching price was found
STATUS_EMPTY = "empty"              # run finished, but the site doesn't list the product
STATUS_TIMEOUT = "timeout"          # we gave up waiting
STATUS_FAILED = "failed"            # TinyFish reported the run as failed
STATUS_ERROR = "error"              # could not be queued / API error
STATUS_NOT_STARTED = "not_started"  # overall time limit hit before it began

# Worth retrying. STATUS_EMPTY is deliberately excluded: retrying "not listed" just costs credits.
RETRYABLE = frozenset({STATUS_TIMEOUT, STATUS_FAILED, STATUS_ERROR, STATUS_NOT_STARTED})

STATUS_ICON = {
    STATUS_OK: "✅", STATUS_EMPTY: "➖", STATUS_TIMEOUT: "⏱️",
    STATUS_FAILED: "❌", STATUS_ERROR: "❌", STATUS_NOT_STARTED: "⏳",
}
STATUS_LABEL = {
    STATUS_EMPTY: "not listed", STATUS_TIMEOUT: "timed out", STATUS_FAILED: "failed",
    STATUS_ERROR: "error", STATUS_NOT_STARTED: "not started",
}


@dataclass
class Result:
    """Outcome of one Task."""

    status: str
    offers: list[dict[str, Any]] = field(default_factory=list)
    notes: str = ""
    run_id: str | None = None


@dataclass
class Options:
    """Run settings."""

    country: str = "IN"          # proxy country, so retailers show local prices
    max_per_site: int = 1        # listings (e.g. storage variants) to collect per site
    max_concurrent: int = 4      # agent runs active at once
    per_run_min: float = 8       # give up on a single run after this many minutes
    overall_min: float = 40      # stop the whole batch after this many minutes
    fast_mode: bool = True       # cap agent actions so it stops hunting for missing products
    stealth: bool = True         # TinyFish stealth browser profile (see docs/RESPONSIBLE_USE.md)
    poll_seconds: float = 6      # pause between status checks
    submit_pause: float = 0.3    # pause between queueing runs
