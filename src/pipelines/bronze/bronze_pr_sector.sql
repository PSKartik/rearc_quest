-- Bronze: raw BLS sector mapping (pr.sector), verbatim strings.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_sector (
  CONSTRAINT sector_code_present EXPECT (sector_code IS NOT NULL AND length(sector_code) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.sector mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS sector_code,
  _c1 AS sector_name,
  _c2 AS display_level,
  _c3 AS selectable,
  _c4 AS sort_sequence
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.sector',
  format => 'csv',
  sep => '\t',
  header => false
);