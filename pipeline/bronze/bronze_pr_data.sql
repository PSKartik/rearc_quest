-- Bronze: raw BLS PPI observations from pr.data.0.Current.
-- Read verbatim as tab-delimited strings (no interpretation in bronze).
-- The embedded header row fails the year_format constraint and is dropped;
-- missing-value rows ('-') survive here as raw strings and are dropped in silver.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_data (
  CONSTRAINT series_id_present EXPECT (series_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT year_format EXPECT (year RLIKE '^(19|20)[0-9]{2}$') ON VIOLATION DROP ROW,
  CONSTRAINT period_present EXPECT (period IS NOT NULL AND length(period) > 0)
)
COMMENT 'Raw BLS pr.data.0.Current observations, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS series_id,
  _c1 AS year,
  _c2 AS period,
  _c3 AS value,
  _c4 AS footnote_codes
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.data.0.Current',
  format => 'csv',
  sep => '\t',
  header => false
);