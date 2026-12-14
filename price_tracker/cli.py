"""Command line interface:  python -m price_tracker  (or the ``price-tracker`` command)."""

from __future__ import annotations

import argparse
import sys

from .agent import make_client
from .analysis import add_summary_columns, build_df, build_pivot, retry_candidates
from .config import DEFAULT_PRODUCTS, SITES
from .models import STATUS_OK, Options, Task
from .runner import run_tasks
from .settings import get_secret


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="price-tracker",
        description="Compare live prices on Amazon.in, Flipkart, Croma and Reliance Digital "
                    "using TinyFish web agents. Needs TINYFISH_API_KEY in the environment.",
    )
    p.add_argument("--country", default="IN", help="proxy country code (default: IN)")
    p.add_argument("--sites", nargs="+", choices=list(SITES), default=list(SITES), metavar="SITE",
                   help=f"sites to check (default: all). Choices: {', '.join(SITES)}")
    p.add_argument("--category", choices=[*DEFAULT_PRODUCTS, "all"], default="all")
    p.add_argument("--only", nargs="+", metavar="TEXT",
                   help="only products whose name contains any of these (case-insensitive)")
    p.add_argument("--max-per-site", type=int, default=1)
    p.add_argument("--concurrency", type=int, default=4, help="agent runs at once (default: 4)")
    p.add_argument("--per-run-min", type=float, default=8, help="give up on a run after N minutes")
    p.add_argument("--overall-min", type=float, default=40, help="stop the batch after N minutes")
    p.add_argument("--retries", type=int, default=1, help="retry timed-out/failed checks N times")
    p.add_argument("--no-fast", action="store_true", help="don't cap agent actions")
    p.add_argument("--no-stealth", action="store_true", help="use the standard browser profile")
    p.add_argument("--out", default="india_prices.csv", help="CSV output path")
    p.add_argument("--summary", action="store_true", help="also print a Claude summary (needs ANTHROPIC_API_KEY)")
    return p.parse_args(argv)


def select_tasks(category: str, only: list[str] | None, sites: list[str]) -> list[Task]:
    needles = [n.lower() for n in only] if only else None
    tasks = []
    for cat, products in DEFAULT_PRODUCTS.items():
        if category not in ("all", cat):
            continue
        for product in products:
            if needles and not any(n in product.lower() for n in needles):
                continue
            tasks.extend(Task(cat, product, site) for site in sites)
    return tasks


def _progress(done: int, total: int, running: int, waiting: int) -> None:
    print(f"\r{done}/{total} done | {running} running | {waiting} waiting   ", end="", file=sys.stderr, flush=True)


def main(argv=None) -> int:
    args = parse_args(argv)
    api_key = get_secret("TINYFISH_API_KEY")
    if not api_key:
        print("Set the TINYFISH_API_KEY environment variable first.", file=sys.stderr)
        return 2

    tasks = select_tasks(args.category, args.only, args.sites)
    if not tasks:
        print("No products matched.", file=sys.stderr)
        return 2

    opts = Options(
        country=args.country.upper(), max_per_site=args.max_per_site, max_concurrent=args.concurrency,
        per_run_min=args.per_run_min, overall_min=args.overall_min,
        fast_mode=not args.no_fast, stealth=not args.no_stealth,
    )
    print(f"Running {len(tasks)} checks (this uses TinyFish credits)...", file=sys.stderr)
    client = make_client(api_key)
    results: dict = {}
    run_tasks(client, tasks, results, opts, on_progress=_progress)
    for attempt in range(args.retries):
        todo = retry_candidates(results, tasks)
        if not todo:
            break
        print(f"\nRetrying {len(todo)} timed-out/failed checks (round {attempt + 1})...", file=sys.stderr)
        run_tasks(client, todo, results, opts, on_progress=_progress)
    print(file=sys.stderr)

    df = build_df(results)
    if df.empty:
        print("No prices found.")
    else:
        summary = add_summary_columns(build_pivot(df, results))
        print(summary.to_string(na_rep="-", float_format=lambda x: f"Rs {x:,.0f}"))
        df.to_csv(args.out, index=False)
        print(f"\nSaved {len(df)} listings to {args.out}")

    missing = [(t, r) for t, r in results.items() if r.status != STATUS_OK]
    if missing:
        print("\nNo price for:")
        for t, r in missing:
            print(f"  {t.product} on {t.site}: {r.status} ({r.notes})")

    if args.summary and not df.empty:
        from .ai_summary import summarize

        print("\n" + summarize(df, api_key=get_secret("ANTHROPIC_API_KEY")))
    return 0
