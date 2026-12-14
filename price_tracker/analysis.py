"""Turn raw results into tables: listings, comparison pivot, status grid, retry list."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from .config import SITES
from .models import (
    RETRYABLE,
    STATUS_ICON,
    STATUS_LABEL,
    STATUS_OK,
    Result,
    Task,
)

INDEX_NAMES = ["category", "product"]


def results_index(results: dict[Task, Result]) -> pd.MultiIndex:
    """(category, product) pairs in the order they first appear."""
    pairs = list(dict.fromkeys((t.category, t.product) for t in results))
    if not pairs:
        return pd.MultiIndex.from_arrays([[], []], names=INDEX_NAMES)
    return pd.MultiIndex.from_tuples(pairs, names=INDEX_NAMES)


def sites_in(results: dict[Task, Result]) -> list[str]:
    present = {t.site for t in results}
    return [s for s in SITES if s in present]


def build_df(results: dict[Task, Result]) -> pd.DataFrame:
    """One row per listing found."""
    rows = []
    for task, result in results.items():
        if result.status != STATUS_OK:
            continue
        for offer in result.offers:
            rows.append({
                "category": task.category, "product": task.product, "site": task.site,
                "title": offer.get("title"), "price": offer.get("price"), "mrp": offer.get("mrp"),
                "configuration": offer.get("configuration"), "in_stock": offer.get("in_stock"),
                "url": offer.get("url"),
            })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        df = df.dropna(subset=["price"]).reset_index(drop=True)
    return df


def build_pivot(df: pd.DataFrame, results: dict[Task, Result]) -> pd.DataFrame:
    """Lowest price per product (rows) per site (columns)."""
    index, sites = results_index(results), sites_in(results)
    if df.empty:
        return pd.DataFrame(index=index, columns=sites, dtype=float)
    pivot = df.groupby(["category", "product", "site"])["price"].min().unstack("site")
    return pivot.reindex(index=index, columns=sites)


def add_summary_columns(pivot: pd.DataFrame) -> pd.DataFrame:
    """Add Lowest, Cheapest site and Spread (highest minus lowest) to a pivot."""
    summary = pivot.copy()
    if summary.empty:
        for col in ("Lowest", "Cheapest site", "Spread"):
            summary[col] = []
        return summary
    summary["Lowest"] = pivot.min(axis=1)
    summary["Cheapest site"] = pivot.apply(lambda r: r.idxmin() if r.notna().any() else "-", axis=1)
    summary["Spread"] = pivot.max(axis=1) - pivot.min(axis=1)
    return summary


def style_summary(summary: pd.DataFrame, sites: list[str]):
    """Pandas Styler: rupee formatting and the cheapest site highlighted in each row."""
    money = sites + ["Lowest", "Spread"]
    return (
        summary.style.format("₹{:,.0f}", subset=money, na_rep="-")
        .highlight_min(axis=1, subset=sites, props="background-color:#c6efce;color:#111")
    )


def status_grid(results: dict[Task, Result]) -> pd.DataFrame:
    """Human-readable status of every check, e.g. '✅ ₹54,999' or '⏱️ timed out'."""
    grid = pd.DataFrame("", index=results_index(results), columns=sites_in(results), dtype=object)
    for task, result in results.items():
        icon = STATUS_ICON[result.status]
        if result.status == STATUS_OK:
            prices = [o["price"] for o in result.offers if o.get("price") is not None]
            text = f"{icon} ₹{min(prices):,.0f}"
        else:
            text = f"{icon} {STATUS_LABEL[result.status]}"
        grid.loc[(task.category, task.product), task.site] = text
    return grid


def retry_candidates(results: dict[Task, Result], tasks: Iterable[Task]) -> list[Task]:
    """Previously attempted tasks that timed out, failed or never started."""
    return [t for t in tasks if t in results and results[t].status in RETRYABLE]
