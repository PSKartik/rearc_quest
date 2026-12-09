-- Bronze: raw BLS class mapping (pr.class), verbatim strings.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_class (
  CONSTRAINT class_code_present EXPECT (class_code IS NOT NULL AND length(class_code) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.class mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS class_code,
  _c1 AS class_text,
  _c2 AS display_level,
  _c3 AS selectable,
  _c4 AS sort_sequence
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.class',
  format => 'csv',
  sep => '\t',
  header => false
);