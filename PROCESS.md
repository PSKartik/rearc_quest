# REARC Data Engineering Quest — Process Documentation

Project: BLS PPI (`pr`) time-series + US population → medallion lakehouse on Databricks.
Author: Karthik Pandithar · December 2026

## 1. Architecture

```
BLS download site                  Data USA / World Bank API
  pr.* flat files (12)               US annual population (raw JSON)
        │                                   │
        └──── sync_bls_pr.py (stdlib Python, identifying User-Agent)
                     │  manifest-driven incremental sync (add/update/delete)
                     ▼
      UC Volume /Volumes/main/rearc_quest/raw_landing/
                     │
                     ▼  Lakeflow Spark Declarative Pipeline (serverless)
        ┌──────────────────────────────────────────────┐
        │ BRONZE (10 MVs)  raw strings as downloaded     │
        │   bronze_pr_data, bronze_pr_series,           │
        │   bronze_pr_{class,measure,sector,duration,    │
        │   period,seasonal,footnote},                   │
        │   bronze_population (verbatim JSON payload)  │
        │ SILVER (3 MVs)   clean, typed, deduped, joined │
        │   silver_bls_data (label per series_id),       │
        │   silver_bls_series, silver_population        │
        │ GOLD (3 MVs)    analytical outputs             │
        │   gold_population_stats_2013_2018             │
        │   gold_best_year_per_series                    │
        │   gold_prs30006032_q01_vs_population          │
        └──────────────────────────────────────────────┘
              primary: Spark SQL · alternate: gold_pyspark_alternatives.py
```

- **Ingestion script:** `src/ingestion/sync_bls_pr.py` — one script for both sources.
- **Pipeline source:** `src/pipelines/{bronze,silver,gold}/*.sql` (one dataset per file).
- **Pipeline (workspace):** `rearc_quest_pipeline` (id `13048729-f9c6-48fb-bf16-4a2a94d08b84`),
  serverless, publishing to `main.rearc_quest`.

## 2. Ingestion layer (no hardcoding)

`src/ingestion/sync_bls_pr.py` discovers the BLS file list dynamically from the directory
index page of https://download.bls.gov/pub/time.series/pr/ — filenames are
never hardcoded (the same script can sync any series directory via `--url`).

- **Compliant User-Agent** (`Karthik Pandithar karthik.pandithar32@gmail.com`) is
  sent on every request; BLS rejects bare default agents with HTTP 403. A 403
  surfaces an actionable error message instead of a stack trace.
- **Incremental sync:** a manifest (`_sync_manifest.json` in the volume) records
  each file's remote byte size and index mtime. Unchanged files are skipped with
  zero HTTP transfer; changed files are re-downloaded atomically (`.part` +
  rename, size verified); files that disappear upstream are deleted locally.
- Verified behavior: first run 12 added; immediate re-run 12 unchanged / 0
  downloads (idempotent); simulated upstream update re-downloaded only the one
  changed file; simulated deleted file was removed.
- **Population API:** the same script fetches the US national population time
  series and stores the **raw JSON payload verbatim** as `population_raw.json`.
  Per the Data USA docs the primary endpoint is the current tesseract API
  (`api.datausa.io/tesseract/data.jsonrecords?...`); the legacy `/api/data`
  endpoint is retired (404). During development the tesseract API was down
  (server-side ClickHouse failure — "No space left on device", HTTP 500), so the
  script automatically falls back to the documented, key-free World Bank
  indicators API (`SP.POP.TOTL` for the USA) and records the winning source in
  `_population_meta.json` (source, URL, sha256, timestamp). Silver parses both
  payload shapes, so no code change is needed when Data USA recovers.

## 3. Bronze layer

One materialized view per raw file, read verbatim from the volume as tab-
delimited strings (`read_files`, `sep => '\t'`, `header => false`, explicit
`_cN → name` renames so the padded BLS header never pollutes column names).
Schema/non-null expectations filter structural garbage at the door:

- `bronze_pr_data`: `series_id_present` + `year_format` (YYYY in 1900s/2000s) drop
  the embedded header row (1 row) and blank rows; everything else passes raw.
- Mapping files: code-present expectations drop blank/header junk rows
  (e.g. `pr.seasonal` has a trailing blank line).
- `bronze_population`: the whole payload as one string; `payload_present` is a
  FAIL-level expectation — no pipeline refresh without a real payload.

Row counts from the completed first update: bronze_pr_data 46,280 written /
1 dropped (header); bronze_pr_series 338; maps 3 / 23 / 7 / 5 / 6 / 3 / 2;
bronze_population 1 row (the raw document).

## 4. Silver layer

- `silver_bls_series` — trims padded strings, TRY_CASTs years, drops the header
  row via a `^PRS[0-9]+$` pattern expectation, deduplicates to one row per
  series_id (337 series).
- `silver_bls_data` — the analytical fact table: TRY_CAST year→INT, value→DOUBLE
  (missing `-` becomes NULL and is dropped by the `valid_observation`
  expectation), deduplicated to one row per (series_id, year, period)
  (46,280 rows), then **joined with the series dictionary and mapping files so
  every row carries a human-readable `series_title` plus sector/measure names**.
- `silver_population` — parses the raw payload with VARIANT functions
  (`parse_json` + `variant_get`), supporting both the worldbank `[meta, records]`
  and datausa `{"data": [...]}` shapes; one row per year (66 years, 1960-2025),
  with year/population non-null expectations.

## 5. Gold layer (dual implementation)

**Primary: Spark SQL** materialized views in `src/pipelines/gold/` (refreshed by the
pipeline, expectations enforced). **Secondary: PySpark DataFrame API** in
`src/analysis/gold_pyspark_alternatives.py`, kept in the repo as the documented alternative;
both read the same Silver tables and produce identical schemas and values.

1. `gold_population_stats_2013_2018` — mean & (sample) std dev of US population
   2013-2018; a FAIL expectation `years_count = 6` is a hard validation gate.
2. `gold_best_year_per_series` — per series_id, the year with the max sum of
   Q01-Q04 values, with the human-readable `series_title` (283 rows).
3. `gold_prs30006032_q01_vs_population` — PRS30006032 ("Hours worked for the
   Manufacturing sector, % Change from previous quarter") Q01 values per year
   joined with annual population (31 rows).

## 6. Validation of all 3 outputs

Every Gold output was cross-checked against an **independent pandas
computation straight from the raw files in the volume** (not from the pipeline
tables):

| Query | Pipeline result | Independent check | Match |
| --- | --- | --- | --- |
| 2013-2018 population mean / std | 322,881,748.17 / 4,474,712.10 | identical from raw JSON (n=6, 2013-2018) | ✅ |
| Best year per series | 283 rows | 283 rows recomputed; 0 year / sum / title mismatches | ✅ |
| PRS30006032 Q01 + population | 31 rows (1995-2025) | 31-row join rebuilt from raw file + raw JSON; all values & populations equal | ✅ |

Note: the raw file has 32 Q01 rows for PRS30006032 (1987-2026); the 2026 row
has no population match yet (population series currently ends at 2025), so the
inner join yields 31 rows. A LEFT JOIN variant would keep it with a NULL
population — chosen semantics documented here deliberately.

## 7. SQL vs. PySpark choices

- **Spark SQL (primary):** the medallion layers are set-based transforms
  (projection, filter, cast, window-dedup, join, group-by) over SQL-native
  `read_files`/expectations; SQL keeps each dataset declarative, one-file-per-
  dataset, and lets expectations live inside the DDL where the pipeline UI
  surfaces their metrics. SQL is also the natural language for the analytical
  Gold queries.
- **PySpark (secondary):** kept for the Gold layer as the required second
  implementation; DataFrame API suits programmatic composition and unit
  testing. It deliberately mirrors the SQL semantics (same windows, same
  tie-break ordering) so results are interchangeable.
- Trade-off summary: SQL = faster iteration + inline expectations; PySpark =
  richer programmatic control (UDF-level logic, dynamic schemas). For this
  workload the SQL set semantics fully suffice.

## 8. Incremental sync & production trade-offs

- The **sync script** is idempotent and incremental at the HTTP/file layer
  (manifest of size+mtime; BLS publishes monthly refreshes in place).
- The **pipeline uses materialized views**, not streaming tables: the sync
  script *replaces* files in place, and Auto Loader would not reliably
  re-ingest same-path modified files. MVs re-read current volume contents each
  refresh; on serverless pipelines Databricks auto-incrementalizes MV refreshes
  where feasible (source volume files are non-Delta, so bronze refreshes are
  full recomputes — fine at this data size, ~6 MB).
- Production trade-offs:
  - At 1000× this size, I would land files under dated keys and use Auto
    Loader + streaming tables, keeping the manifest only for the listing diff.
  - Retry/backoff and per-file failure isolation already exist; a production
    version would add alerting on non-zero `dropped_rows` and on the population
    source flipping to fallback.
  - Secrets/PII: none involved; population data is public aggregate statistics.
  - The population FAIL expectation `years_count = 6` is a deliberate hard gate;
    if the upstream window ever legitimately changes, it forces a conscious
    decision rather than silent drift.

## 9. Deployment approach

`databricks.yml` defines a **Declarative Automation Bundle (DAB)** that deploys
the pipeline (serverless, catalog/schema parameterized) plus a daily-refresh job
(`schedule` → `pipeline_task`). Workflow:

```
databricks bundle validate --target dev
databricks bundle deploy  --target dev
databricks bundle run     rearc_quest_daily_refresh --target dev
```

The ingest step (`src/ingestion/sync_bls_pr.py` as a job `python_file_task` chained before the
pipeline task) is documented in the bundle comments — enable it once the job's
compute environment is chosen. Alternatively, schedule the script via a
Databricks job directly. Path resolution for `libraries.glob`/`root_path` is
relative to the bundle root and should be confirmed with `bundle validate`.

## 10. AI usage & verification

AI assistance (Databricks Genie Code) was used for: scaffolding the UC
schema/volume + Git setup, writing the sync script, authoring the pipeline SQL,
running the pipeline, and drafting this documentation. **Everything material
was independently verified, not just executed:**

- BLS sync: byte sizes of all 12 files compared against the remote index;
  idempotence (re-run → 0 downloads), update and deletion paths tested with
  simulated manifest states.
- Population payload: validated as parseable JSON; source recorded in meta.
- Pipeline: dry run + full update COMPLETED (update ids `5c3190e5` and
  `13af5aac`); all 16 datasets COMPLETED with row counts read from the pipeline
  event log.
- Gold outputs: all three cross-validated against independent pandas
  recomputations from the raw volume files (see §6) — 0 mismatches.
- One validation bug was found and fixed along the way (a 5-column file read
  with 4 names shifted columns in the *validation* code, not the pipeline).

## 11. Retrospective

- What worked: probing the real endpoints first (BLS index HTML, Data USA
  outage, World Bank fallback) before writing code; manifest-based skip logic
  made re-runs free; expectations caught the header/blank rows at the door; the
  dual-shape population parse means a Data USA recovery needs no code change.
- What I'd do differently: start from a DAB so the pipeline is source-controlled
  from day one; parameterize the BLS series directory as a pipeline-level
  variable instead of a script default; add a data-quality dashboard on
  expectation metrics.
- Surprises: Data USA's classic API is retired and its replacement was down
  (disk-full on their backend); BLS files are CRLF tab-delimited with padded
  strings and embedded header rows — all handled in bronze/silver expectations.
