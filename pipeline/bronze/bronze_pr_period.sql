-- Bronze: raw BLS period mapping (pr.period), verbatim strings.
CREATE OR REFRESH MATERIALIZED VIEW bronze_pr_period (
  CONSTRAINT period_present EXPECT (period IS NOT NULL AND length(period) > 0) ON VIOLATION DROP ROW
)
COMMENT 'Raw BLS pr.period mapping, as-downloaded tab-delimited strings'
AS SELECT
  _c0 AS period,
  _c1 AS period_abbr,
  _c2 AS period_name
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/pr.period',
  format => 'csv',
  sep => '\t',
  header => false
);