-- Gold query 1: mean and standard deviation of the US population, 2013-2018.
-- The six_years_expected constraint is the validation gate: an update fails
-- if the window no longer contains exactly six annual observations.
CREATE OR REFRESH MATERIALIZED VIEW gold_population_stats_2013_2018 (
  CONSTRAINT six_years_expected EXPECT (years_count = 6) ON VIOLATION FAIL UPDATE,
  -- DQ-01 trend gate: the mean must stay within +/-2% of the validated
  -- historical level (322,881,748). An out-of-trend mean FAILS the update, so
  -- the bad version is never published and consumers keep the last good data.
  CONSTRAINT dq01_mean_within_historical_trend EXPECT (mean_population BETWEEN 316000000 AND 330000000) ON VIOLATION FAIL UPDATE
)
COMMENT 'US population mean and standard deviation over 2013-2018'
AS SELECT
  ROUND(AVG(population), 2) AS mean_population,
  ROUND(STDDEV(population), 2) AS stddev_population,
  MIN(year) AS first_year,
  MAX(year) AS last_year,
  COUNT(*) AS years_count
FROM silver_population
WHERE year BETWEEN 2013 AND 2018;