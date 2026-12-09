-- Bronze: raw BLS measure mapping (pr.measure), verbatim strings.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_measure (
  CONSTRAINT measure_code_present EXPECT (measure_code IS NOT NULL AND length(measure_code) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.measure mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS measure_code,
  _c1 AS measure_text,
  _c2 AS display_level,
  _c3 AS selectable,
  _c4 AS sort_sequence
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.measure',
  format => 'csv',
  sep => '\t',
  header => false
);