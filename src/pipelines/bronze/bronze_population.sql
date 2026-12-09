-- Bronze: the raw population API payload, stored verbatim.
-- The ingestion script writes exactly the bytes served by the API to
-- population_raw.json (see ../sync_bls_pr.py); _population_meta.json records
-- which source produced it. Bronze keeps the whole document as one string.
CREATE OR REFRESH MATERIALIZED VIEW bronze_population (
  CONSTRAINT payload_present EXPECT (payload IS NOT NULL AND length(payload) > 0) ON VIOLATION FAIL UPDATE,
  CONSTRAINT looks_like_json EXPECT (payload LIKE '[%' OR payload LIKE '{%')
)
COMMENT 'Raw population API payload (population_raw.json) as a single verbatim JSON document'
AS SELECT value AS payload
FROM read_files(
  '/Volumes/main/rearc_quest/raw_landing/population_raw.json',
  format => 'text'
);