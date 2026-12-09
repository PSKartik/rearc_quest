-- DQ-01: trend-integrity control between Silver and Gold.
-- Computes ONE control row on every refresh:
--   * population YoY trend control chart (mean +/- 3 sigma of the 1960-2025
--     history; calibrated 2026-12-09: mean 0.00986, sd 0.00262 — the single
--     >3-sigma historical year is 2021, the known COVID-era growth dip, so the
--     gate tolerates at most 1 out-of-trend year),
--   * 2013-2018 population mean band (+/-2% around the validated level),
--   * row-volume bands on the fact table and both Gold joins.
-- Every constraint is ON VIOLATION FAIL UPDATE: if a control breaches, this
-- view's update fails, no new bad version is published, and downstream
-- consumers keep reading the last known-good control state (stop-the-line).
-- Control results are recorded in docs/dq/DQ-01_results.md each run.
CREATE OR REFRESH MATERIALIZED VIEW gold_dq_01_trend_controls (
  CONSTRAINT dq01_population_yoy_in_trend EXPECT (population_yoy_out_of_trend <= 1) ON VIOLATION FAIL UPDATE,
  CONSTRAINT dq01_population_mean_in_band EXPECT (mean_population_2013_2018 BETWEEN 316000000 AND 330000000) ON VIOLATION FAIL UPDATE,
  CONSTRAINT dq01_observation_volume_in_band EXPECT (silver_bls_data_rows BETWEEN 44000 AND 50000) ON VIOLATION FAIL UPDATE,
  CONSTRAINT dq01_best_year_volume_in_band EXPECT (best_year_rows BETWEEN 270 AND 300) ON VIOLATION FAIL UPDATE,
  -- Recalibrated 2026-12-09 for the datausa primary source (ACS 1-year:
  -- 2013-2024, no 2020 release -> 11 join years; band tolerates one missing
  -- year and new annual additions before recalibration).
  CONSTRAINT dq01_prs_join_volume_in_band EXPECT (prs_rows BETWEEN 10 AND 13) ON VIOLATION FAIL UPDATE
)
COMMENT 'DQ-01: trend and volume control gates; a breach fails the update so out-of-trend data is not consumed'
AS
WITH pop AS (
  SELECT year, population FROM silver_population
),
yoy AS (
  SELECT year,
         (population - LAG(population) OVER (ORDER BY year))
           / LAG(population) OVER (ORDER BY year) AS yoy
  FROM pop
),
trend AS (
  SELECT AVG(yoy) AS yoy_mean, STDDEV(yoy) AS yoy_sd
  FROM yoy WHERE yoy IS NOT NULL
)
SELECT
  (SELECT COUNT(*)
     FROM yoy y, trend t
     WHERE y.yoy IS NOT NULL AND ABS(y.yoy - t.yoy_mean) > 3 * t.yoy_sd
  ) AS population_yoy_out_of_trend,
  (SELECT AVG(population) FROM pop WHERE year BETWEEN 2013 AND 2018) AS mean_population_2013_2018,
  (SELECT COUNT(*) FROM silver_bls_data) AS silver_bls_data_rows,
  (SELECT COUNT(*) FROM gold_best_year_per_series) AS best_year_rows,
  (SELECT COUNT(*) FROM gold_prs30006032_q01_vs_population) AS prs_rows;