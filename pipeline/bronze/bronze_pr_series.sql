-- Bronze: raw BLS series dictionary (pr.series), verbatim strings.
-- 13 tab-delimited columns; header row kept raw, dropped in silver.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_series (
  CONSTRAINT series_id_present EXPECT (series_id IS NOT NULL) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.series dictionary, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS series_id,
  _c1 AS sector_code,
  _c2 AS class_code,
  _c3 AS measure_code,
  _c4 AS duration_code,
  _c5 AS seasonal,
  _c6 AS base_year,
  _c7 AS footnote_codes,
  _c8 AS series_title,
  _c9 AS begin_year,
  _c10 AS begin_period,
  _c11 AS end_year,
  _c12 AS end_period
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.series',
  format => 'csv',
  sep => '\t',
  header => false
);