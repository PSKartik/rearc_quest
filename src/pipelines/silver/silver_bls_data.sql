-- Silver: cleaned, typed, deduplicated BLS observations, joined with the
-- series dictionary and mapping files so each series_id carries a
-- human-readable series_title plus sector/measure names.
--   * type-cast: year INT, value DOUBLE (missing '-' values -> NULL -> dropped)
--   * dedup:     one row per (series_id, year, period)
--   * join:      silver_bls_series (title), bronze_pr_sector, bronze_pr_measure
CREATE OR REFRESH MATERIALIZED VIEW silver_bls_data (
  CONSTRAINT valid_observation EXPECT (
    series_id IS NOT NULL
    AND year BETWEEN 1900 AND 2100
    AND period IS NOT NULL
    AND `value` IS NOT NULL
  ) ON VIOLATION DROP ROW,
  CONSTRAINT valid_period EXPECT (period RLIKE '^(Q0[1-8]|M(0[1-9]|1[0-3])|S0[1-3])$'),
  -- DQ-01 general sanity: every fact row must resolve to a series dictionary
  -- entry (an unmatched series surfaces here instead of silently losing its label).
  CONSTRAINT labelled EXPECT (series_title IS NOT NULL)
)
COMMENT 'Clean BLS observations with human-readable series labels; one row per (series_id, year, period)'
AS
WITH typed AS (
  SELECT
    TRIM(series_id) AS series_id,
    TRY_CAST(year AS INT) AS year,
    TRIM(period) AS period,
    TRY_CAST(`value` AS DOUBLE) AS `value`,
    TRIM(footnote_codes) AS footnote_codes
  FROM bronze_pr_data
),
dedup AS (
  SELECT *,
    ROW_NUMBER() OVER (PARTITION BY series_id, year, period ORDER BY footnote_codes DESC) AS rn
  FROM typed
)
SELECT
  d.series_id,
  d.year,
  d.period,
  d.`value`,
  s.series_title,
  s.sector_code,
  TRIM(sec.sector_name) AS sector_name,
  s.measure_code,
  TRIM(m.measure_text) AS measure_text,
  s.seasonal
FROM dedup d
LEFT JOIN silver_bls_series s ON d.series_id = s.series_id
LEFT JOIN (
  SELECT TRIM(sector_code) AS sector_code, TRIM(sector_name) AS sector_name
  FROM bronze_pr_sector
  WHERE TRY_CAST(sector_code AS INT) IS NOT NULL
) sec ON TRIM(s.sector_code) = sec.sector_code
LEFT JOIN (
  SELECT TRIM(measure_code) AS measure_code, TRIM(measure_text) AS measure_text
  FROM bronze_pr_measure
  WHERE TRY_CAST(measure_code AS INT) IS NOT NULL
) m ON TRIM(s.measure_code) = m.measure_code
WHERE d.rn = 1;