"""DQ-01: assertions on the gold_dq_01_trend_controls control row.

Verifies that every DQ-01 control metric currently materialized in the
control view is inside its band — the same bands the pipeline's FAIL
expectations enforce at refresh time. If a band is breached in the future,
the pipeline update fails (stop-the-line) AND this test fails loudly.

Requires an active Spark session with access to main.rearc_quest.

Run from the repo root:
    python -m pytest tests/test_dq_01_controls.py -v

On a Databricks /Workspace checkout, add "--assert=plain -p no:cacheprovider"
(the mount cannot host __pycache__ dirs; see README).
"""

from pyspark.sql import SparkSession

GOLD_SCHEMA = "main.rearc_quest"


def _spark() -> SparkSession:
    active = SparkSession.getActiveSession()
    return active if active is not None else SparkSession.builder.getOrCreate()


def test_dq01_control_row_exists_and_single():
    df = _spark().table(f"{GOLD_SCHEMA}.gold_dq_01_trend_controls")
    assert df.count() == 1


def test_dq01_population_yoy_trend_in_control():
    row = _spark().table(f"{GOLD_SCHEMA}.gold_dq_01_trend_controls").collect()[0]
    # tolerate at most the one known historical anomaly (2021 COVID dip)
    assert row["population_yoy_out_of_trend"] <= 1


def test_dq01_population_mean_in_band():
    row = _spark().table(f"{GOLD_SCHEMA}.gold_dq_01_trend_controls").collect()[0]
    assert 316_000_000 <= row["mean_population_2013_2018"] <= 330_000_000
    # and it must equal the validated golden value within rounding
    assert abs(row["mean_population_2013_2018"] - 322_881_748.17) < 0.01


def test_dq01_row_volume_controls_in_band():
    row = _spark().table(f"{GOLD_SCHEMA}.gold_dq_01_trend_controls").collect()[0]
    assert 44_000 <= row["silver_bls_data_rows"] <= 50_000
    assert 270 <= row["best_year_rows"] <= 300
    assert 30 <= row["prs_rows"] <= 35
