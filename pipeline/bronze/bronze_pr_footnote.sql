-- Bronze: raw BLS footnote mapping (pr.footnote), verbatim strings.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_footnote (
  CONSTRAINT footnote_code_present EXPECT (footnote_code IS NOT NULL AND length(footnote_code) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.footnote mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS footnote_code,
  _c1 AS footnote_text
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.footnote',
  format => 'csv',
  sep => '\t',
  header => false
);