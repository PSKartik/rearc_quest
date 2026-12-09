-- Silver: annual US total population, parsed out of the raw API payload.
-- Supports both payload shapes the ingestion script can store:
--   worldbank: [meta, [{"date": "2013", "value": 316726282, ...}, ...]]
--   datausa:   {"data": [{"Year": 2013, "Population": 316726282, ...}, ...]}
-- Only one branch yields rows for a given payload; the other returns zero rows.
CREATE OR REFRESH MATERIALIZED VIEW silver_population (
  CONSTRAINT valid_year EXPECT (year IS NOT NULL AND year BETWEEN 1900 AND 2100) ON VIOLATION DROP ROW,
  CONSTRAINT valid_population EXPECT (population IS NOT NULL AND population > 0) ON VIOLATION DROP ROW
)
COMMENT 'US annual total population parsed from the raw JSON payload, one row per year'
AS
WITH worldbank AS (
  SELECT
    CAST(variant_get(r, '$.date', 'string') AS INT) AS year,
    CAST(variant_get(r, '$.value', 'bigint') AS BIGINT) AS population,
    'worldbank' AS source
  FROM (
    SELECT explode(variant_get(parse_json(payload), '$[1]', 'array<variant>')) AS r
    FROM bronze_population
  )
),
datausa AS (
  SELECT
    CAST(variant_get(r, '$.Year', 'string') AS INT) AS year,
    CAST(variant_get(r, '$.Population', 'bigint') AS BIGINT) AS population,
    'datausa' AS source
  FROM (
    SELECT explode(variant_get(parse_json(payload), '$.data', 'array<variant>')) AS r
    FROM bronze_population
  )
)
SELECT
  year,
  MAX(population) AS population,
  MAX(source) AS source
FROM (
  SELECT * FROM worldbank
  UNION ALL
  SELECT * FROM datausa
)
GROUP BY year;