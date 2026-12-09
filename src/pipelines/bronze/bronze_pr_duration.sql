-- Bronze: raw BLS duration mapping (pr.duration), verbatim strings.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_duration (
  CONSTRAINT duration_code_present EXPECT (duration_code IS NOT NULL AND length(duration_code) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.duration mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS duration_code,
  _c1 AS duration_text,
  _c2 AS display_level,
  _c3 AS selectable,
  _c4 AS sort_sequence
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.duration',
  format => 'csv',
  sep => '\t',
  header => false
);