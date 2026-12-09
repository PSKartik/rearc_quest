"""Alternative PySpark implementations of the three Gold queries.

The PRIMARY Gold tables are the Spark SQL materialized views in
src/pipelines/gold/ (refreshed by the rearc_quest_pipeline Lakeflow Spark
Declarative Pipeline).
This file is the documented SECOND implementation of the same three queries
using the PySpark DataFrame API, kept in the repo per the dual-implementation
requirement. Each function reads the same Silver tables and produces the
same schema and values as the corresponding SQL view:

    gold_pyspark_alternatives.py            pipeline/gold/*.sql
    ------------------------------------------------------------------
    population_stats_2013_2018()        <-> gold_population_stats_2013_2018
    best_year_per_series()              <-> gold_best_year_per_series
    prs30006032_q01_vs_population()    <-> gold_prs30006032_q01_vs_population

Run from top to bottom in a Databricks notebook/Spark session (built-in
`spark`) or via the `__main__` block. All transformations stay in Spark
DataFrame expressions; nothing is collected to the driver.
"""

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window


def _session() -> SparkSession:
    """Return the active Spark session.

    Works both when this file is pasted into a notebook (where `spark` is a
    builtin) and when it is imported as a module (where the notebook global
    is not visible; SparkSession.getActiveSession() bridges the two).
    """
    active = SparkSession.getActiveSession()
    if active is not None:
        return active
    return SparkSession.builder.getOrCreate()


SILVER_POPULATION = "main.rearc_quest.silver_population"
SILVER_BLS_DATA = "main.rearc_quest.silver_bls_data"
SILVER_BLS_SERIES = "main.rearc_quest.silver_bls_series"


def population_stats_2013_2018():
    """Gold Q1: mean and (sample) standard deviation of US population, 2013-2018.

    Equivalent to gold_population_stats_2013_2018.sql. The SQL version also
    carries the six_years_expected FAIL expectation, which is a pipeline-only
    feature; when using this variant, assert on years_count == 6 yourself.
    """
    return (
        _session().table(SILVER_POPULATION)
        .filter(F.col("year").between(2013, 2018))
        .agg(
            F.round(F.avg("population"), 2).alias("mean_population"),
            F.round(F.stddev("population"), 2).alias("stddev_population"),
            F.min("year").alias("first_year"),
            F.max("year").alias("last_year"),
            F.count("*").alias("years_count"),
        )
    )


def best_year_per_series():
    """Gold Q2: per series, the year with the highest sum of quarterly values,
    with the human-readable series title.

    Equivalent to gold_best_year_per_series.sql. Ranking window mirrors the
    SQL ROW_NUMBER ordering (quarterly_sum DESC, year DESC for deterministic
    tie-breaks).
    """
    quarterly = (
        _session().table(SILVER_BLS_DATA)
        .filter(F.col("period").isin("Q01", "Q02", "Q03", "Q04"))
        .groupBy("series_id", "year")
        .agg(F.sum("value").alias("quarterly_sum"))
    )
    rank_window = Window.partitionBy("series_id").orderBy(
        F.col("quarterly_sum").desc(), F.col("year").desc()
    )
    best = (
        quarterly.withColumn("rn", F.row_number().over(rank_window))
        .filter(F.col("rn") == 1)
        .drop("rn")
    )
    titles = _session().table(SILVER_BLS_SERIES).select("series_id", "series_title")
    return best.join(titles, "series_id").select(
        "series_id",
        "series_title",
        F.col("year").alias("best_year"),
        F.round("quarterly_sum", 4).alias("quarterly_sum"),
    )


def prs30006032_q01_vs_population():
    """Gold Q3: PRS30006032 Q01 observations by year, inner-joined with the
    annual US population on year.

    Equivalent to gold_prs30006032_q01_vs_population.sql.
    """
    data = _session().table(SILVER_BLS_DATA)
    population = _session().table(SILVER_POPULATION)
    return (
        data.filter((F.col("series_id") == "PRS30006032") & (F.col("period") == "Q01"))
        .join(population, "year")
        .select(
            "year",
            "series_id",
            "series_title",
            F.col("value").alias("q01_value"),
            F.col("population").alias("annual_population"),
            F.col("source").alias("population_source"),
        )
    )


if __name__ == "__main__":
    # Demonstrates the three queries; each call is a lazy DataFrame, so the
    # show() actions are what trigger computation.
    print("== Gold Q1: population mean/std 2013-2018 ==")
    population_stats_2013_2018().show()

    print("== Gold Q2: best year per series (283 rows) ==")
    best_year_per_series().show(10, truncate=False)

    print("== Gold Q3: PRS30006032 Q01 vs annual population ==")
    prs30006032_q01_vs_population().orderBy("year").show(10, truncate=False)
