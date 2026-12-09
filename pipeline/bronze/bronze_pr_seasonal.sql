-- Bronze: raw BLS seasonal mapping (pr.seasonal), verbatim strings.
-- The file ends with an empty line; blank rows are dropped by the expectation.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_seasonal (
  CONSTRAINT seasonal_code_present EXPECT (seasonal_code IS NOT NULL AND length(seasonal_code) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.seasonal mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS seasonal_code,
  _c1 AS seasonal_text
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.seasonal',
  format => 'csv',
  sep => '\t',
  header => false
);