-- Silver: cleaned series dimension.
-- Trims BLS's space-padded strings, type-casts years, drops the embedded
-- header row (fails the PRS pattern) and duplicates, keeps one row per series.
CREATE OR REFRESH MATERIALIZED VIEW silver_bls_series (
  CONSTRAINT valid_series_id EXPECT (series_id RLIKE '^PRS[0-9]+$') ON VIOLATION DROP ROW,
  CONSTRAINT valid_title EXPECT (series_title IS NOT NULL AND length(series_title) > 0)
)
COMMENT 'Clean BLS series dictionary: typed years, trimmed strings, one row per series_id'
AS
WITH typed AS (
  SELECT
    TRIM(series_id) AS series_id,
    TRIM(sector_code) AS sector_code,
    TRIM(class_code) AS class_code,
    TRIM(measure_code) AS measure_code,
    TRIM(duration_code) AS duration_code,
    TRIM(seasonal) AS seasonal,
    TRY_CAST(base_year AS INT) AS base_year,
    TRIM(footnote_codes) AS footnote_codes,
    TRIM(series_title) AS series_title,
    TRY_CAST(begin_year AS INT) AS begin_year,
    TRIM(begin_period) AS begin_period,
    TRY_CAST(end_year AS INT) AS end_year,
    TRIM(end_period) AS end_period
  FROM bronze_pr_series
),
dedup AS (
  SELECT *,
    ROW_NUMBER() OVER (PARTITION BY series_id ORDER BY begin_year DESC NULLS LAST) AS rn
  FROM typed
)
SELECT * EXCEPT (rn) FROM dedup WHERE rn = 1;