import pandas as pd

from price_tracker.analysis import (
    add_summary_columns,
    build_df,
    build_pivot,
    retry_candidates,
    status_grid,
)
from price_tracker.models import (
    STATUS_EMPTY,
    STATUS_OK,
    STATUS_TIMEOUT,
    Result,
    Task,
)


def sample_results():
    a_amz = Task("Phones", "iPhone 17", "Amazon.in")
    a_fk = Task("Phones", "iPhone 17", "Flipkart")
    b_amz = Task("Phones", "Pixel 10a", "Amazon.in")
    b_fk = Task("Phones", "Pixel 10a", "Flipkart")
    return {
        a_amz: Result(STATUS_OK, [{"title": "x", "price": 80000.0}, {"title": "y", "price": 85000.0}]),
        a_fk: Result(STATUS_OK, [{"title": "x", "price": 79000.0}]),
        b_amz: Result(STATUS_TIMEOUT, notes="no answer"),
        b_fk: Result(STATUS_EMPTY, notes="not listed"),
    }


def test_build_df_one_row_per_listing():
    df = build_df(sample_results())
    assert len(df) == 3
    assert set(df["site"]) == {"Amazon.in", "Flipkart"}


def test_build_df_empty_when_nothing_ok():
    results = {Task("Phones", "X", "Croma"): Result(STATUS_EMPTY)}
    assert build_df(results).empty


def test_pivot_takes_lowest_price_per_site():
    results = sample_results()
    pivot = build_pivot(build_df(results), results)
    assert pivot.loc[("Phones", "iPhone 17"), "Amazon.in"] == 80000.0
    assert pd.isna(pivot.loc[("Phones", "Pixel 10a"), "Flipkart"])


def test_summary_cheapest_site_and_spread():
    results = sample_results()
    summary = add_summary_columns(build_pivot(build_df(results), results))
    row = summary.loc[("Phones", "iPhone 17")]
    assert row["Cheapest site"] == "Flipkart"
    assert row["Lowest"] == 79000.0 and row["Spread"] == 1000.0
    assert summary.loc[("Phones", "Pixel 10a"), "Cheapest site"] == "-"


def test_summary_handles_no_data():
    summary = add_summary_columns(build_pivot(build_df({}), {}))
    assert summary.empty


def test_status_grid_text():
    grid = status_grid(sample_results())
    assert "₹79,000" in grid.loc[("Phones", "iPhone 17"), "Flipkart"]
    assert "timed out" in grid.loc[("Phones", "Pixel 10a"), "Amazon.in"]
    assert "not listed" in grid.loc[("Phones", "Pixel 10a"), "Flipkart"]


def test_retry_only_timeouts_not_empty():
    results = sample_results()
    todo = retry_candidates(results, list(results) + [Task("Phones", "Never run", "Croma")])
    assert todo == [Task("Phones", "Pixel 10a", "Amazon.in")]
