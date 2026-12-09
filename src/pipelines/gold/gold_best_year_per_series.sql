-- Gold query 2: the "best" year for every series — the year whose SUM of the
-- four quarterly values (Q01-Q04) is the highest — with the human-readable
-- series title from the series dictionary.
CREATE OR REFRESH MATERIALIZED VIEW gold_best_year_per_series (
  CONSTRAINT valid_result EXPECT (
    series_id IS NOT NULL AND best_year IS NOT NULL AND quarterly_sum IS NOT NULL
  ) ON VIOLATION DROP ROW,
  CONSTRAINT labelled EXPECT (series_title IS NOT NULL AND length(series_title) > 0),
  -- DQ-01 sanity band (WARN): plausible best years and bounded quarterly
  -- sums (historical max |sum| = 95,020.7); hard stop gates live in
  -- gold_dq_01_trend_controls.
  CONSTRAINT dq01_values_in_sanity_band EXPECT (best_year BETWEEN 1990 AND 2030 AND abs(quarterly_sum) < 150000)
)
COMMENT 'Best year (max sum of quarterly values) per BLS series, with human-readable labels'
AS
WITH quarterly AS (
  SELECT
    series_id,
    year,
    SUM(`value`) AS quarterly_sum
  FROM silver_bls_data
  WHERE period IN ('Q01', 'Q02', 'Q03', 'Q04')
  GROUP BY series_id, year
),
ranked AS (
  SELECT
    series_id,
    year,
    quarterly_sum,
    ROW_NUMBER() OVER (PARTITION BY series_id ORDER BY quarterly_sum DESC, year DESC) AS rn
  FROM quarterly
)
SELECT
  r.series_id,
  s.series_title,
  r.year AS best_year,
  ROUND(r.quarterly_sum, 4) AS quarterly_sum
FROM ranked r
JOIN silver_bls_series s ON r.series_id = s.series_id
WHERE r.rn = 1;