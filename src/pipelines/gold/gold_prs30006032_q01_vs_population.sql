-- Gold query 3: PRS30006032 first-quarter observations across all years,
-- joined with the annual US population on year.
-- PRS30006032 = Hours worked for the Manufacturing sector,
-- % Change from previous quarter (from the series dictionary).
CREATE OR REFRESH MATERIALIZED VIEW gold_prs30006032_q01_vs_population (
  CONSTRAINT valid_rows EXPECT (year IS NOT NULL AND q01_value IS NOT NULL)
)
COMMENT 'PRS30006032 Q01 values joined with annual US population, by year'
AS SELECT
  d.year,
  d.series_id,
  d.series_title,
  d.`value` AS q01_value,
  p.population AS annual_population,
  p.source AS population_source
FROM silver_bls_data d
JOIN silver_population p ON d.year = p.year
WHERE d.series_id = 'PRS30006032'
  AND d.period = 'Q01';