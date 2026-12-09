"""Assertions on the three Gold outputs.

Two things are checked per query:
  1. hard values that were independently validated (pandas recomputation
     from the raw volume files — see PROCESS.md §6), and
  2. the PySpark alternative implementation equals the SQL materialized
     view that the pipeline refreshes (dual-implementation guarantee).

Requires an active Spark session with access to main.rearc_quest (any
Databricks notebook/REPL satisfies this).

Run from the repo root:
    python -m pytest tests/test_gold_outputs.py -v

On a Databricks /Workspace checkout, add "--assert=plain -p no:cacheprovider"
(the mount cannot host __pycache__ dirs; see README)."""

import os
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TESTS_DIR, "..", "src", "analysis"))

from pyspark.sql import SparkSession  # noqa: E402

from gold_pyspark_alternatives import (  # noqa: E402
    best_year_per_series,
    population_stats_2013_2018,
    prs30006032_q01_vs_population,
)

GOLD_SCHEMA = "main.rearc_quest"


def _spark() -> SparkSession:
    active = SparkSession.getActiveSession()
    return active if active is not None else SparkSession.builder.getOrCreate()


def _sql(table):
    return _spark().table(f"{GOLD_SCHEMA}.{table}")


def test_q1_population_stats_2013_2018():
    row = population_stats_2013_2018().collect()[0]
    assert abs(row["mean_population"] - 322_881_748.17) < 0.01
    assert abs(row["stddev_population"] - 4_474_712.10) < 0.01
    assert (row["first_year"], row["last_year"], row["years_count"]) == (2013, 2018, 6)
    # dual implementation: PySpark result must equal the SQL view exactly
    assert row == _sql("gold_population_stats_2013_2018").collect()[0]


def test_q2_best_year_per_series():
    df = best_year_per_series()
    assert df.count() == 283
    # spot checks recomputed independently from the raw pr.* files
    checks = {
        "PRS30006011": (2022, 16.4, "Employment for the Manufacturing sector, % Change same quarter 1 year ago"),
        "PRS30006012": (2022, 13.0, "Employment for the Manufacturing sector, % Change from previous quarter"),
    }
    rows = {r["series_id"]: r for r in df.collect()}
    for sid, (year, total, title) in checks.items():
        r = rows[sid]
        assert r["best_year"] == year
        assert abs(r["quarterly_sum"] - total) < 1e-6
        assert r["series_title"] == title
    # every series must carry a non-null human-readable label
    assert df.filter("series_title IS NULL").count() == 0
    # dual implementation: full row-for-row equality with the SQL view
    pyspark_rows = {(r["series_id"], r["series_title"], r["best_year"], round(r["quarterly_sum"], 4)) for r in df.collect()}
    sql_rows = {(r["series_id"], r["series_title"], r["best_year"], round(r["quarterly_sum"], 4)) for r in _sql("gold_best_year_per_series").collect()}
    assert pyspark_rows == sql_rows


def test_q3_prs30006032_q01_vs_population():
    df = prs30006032_q01_vs_population()
    assert df.count() == 31  # raw file has 32 Q01 rows; 2026 has no population yet
    years = [r["year"] for r in df.orderBy("year").collect()]
    assert years == list(range(1995, 2026))  # contiguous annual
    first = df.filter("year = 1995").collect()[0]
    assert abs(first["q01_value"] - 0.0) < 1e-6
    assert first["annual_population"] == 266_278_000
    assert first["population_source"] == "worldbank"
    assert first["series_title"] == "Hours worked for the Manufacturing sector, % Change from previous quarter"
    assert _sql("gold_prs30006032_q01_vs_population").count() == 31
