# REARC Data Engineering Quest — BLS `pr` Time-Series + US Population Lakehouse

An end-to-end medallion pipeline on Databricks: incremental ingestion of the
BLS Productivity & Costs (`pr`) flat-file directory plus the US national
population API into a Unity Catalog volume, curated through Bronze → Silver →
Gold in a Lakeflow Spark Declarative Pipeline, with a dual implementation
(Spark SQL primary, PySpark alternative), unit tests, and a Declarative
Automation Bundle for deployment.

<img width="1400" height="1540" alt="architecture_vertical" src="https://github.com/user-attachments/assets/ff43ff06-6651-4a2f-bf5f-7f112c8d967a" />


## Folder structure

```
rearc_quest/
├── README.md                     # this file — architecture + scenario playbook
├── PROCESS.md                    # process narrative: choices, validation, retrospective
├── databricks.yml                # Declarative Automation Bundle (DAB) definition
├── REARC Gold Overview.lvdash.json  # AI/BI self-serve dashboard over the Gold layer
├── .github/workflows/ci.yml      # CI/CD: unit tests + bundle validate + gated prod deploy
├── src/
│   ├── ingestion/                # incremental sync package (single main entry)
│   │   ├── sync_bls_pr.py        # MAIN entry: CLI + sync orchestration
│   │   ├── constants.py          # URLs, dest volume, retries, chunk size
│   │   ├── errors.py             # SyncError
│   │   ├── http_client.py        # retried GETs + atomic streaming download
│   │   ├── listing.py            # remote index parsing (no hardcoded names)
│   │   ├── manifest.py           # manifest I/O + pure plan_sync diff
│   │   └── population.py         # population payload fetch + idempotent store
│   ├── pipelines/                # one SQL file per dataset (SDP source of truth)
│   │   ├── bronze/               # 10 raw materialized views over the volume files
│   │   ├── silver/               # 3 clean/typed/deduped/labelled views
│   │   └── gold/                 # 3 analytical outputs + DQ-01 trend control view
│   └── analysis/
│       └── gold_pyspark_alternatives.py  # same 3 Gold queries, PySpark DataFrame API
├── docs/
│   ├── dq/                       # DQ-01 control results, recorded each run
│   ├── evidence/                 # machine-readable validation evidence (CSV/MD + digests)
│   └── policies/                 # read-only analyst grants (Gold layer only)
└── tests/
    ├── test_sync_bls_pr.py       # unit tests: index parsing + manifest diff (no network)
    ├── test_gold_outputs.py     # value assertions + SQL-vs-PySpark equivalence
    └── test_dq_01_controls.py   # DQ-01 control-row band assertions
```

Separation of concerns: `ingestion` moves bytes, `pipelines` transforms data,
`analysis` holds the alternate Gold implementation, `tests` verify both.

## Architecture

```
BLS download site (12 flat files)      Data USA tesseract / World Bank API
            │                                    │
            └────── src/ingestion/sync_bls_pr.py ──────┘
                    manifest-driven incremental sync (add/update/delete,
                    identifying User-Agent, atomic writes, retries)
                                │
                                ▼
        UC Volume /Volumes/main/rearc_quest/raw_landing/  (raw, as-downloaded)
                                │
                                ▼  rearc_quest_pipeline (serverless SDP)
        ┌──────── BRONZE — 10 MVs, raw strings, non-null/schema expectations
        │           bronze_pr_data 46,280 obs · bronze_pr_series 338 · maps
        │           bronze_population (verbatim JSON payload)
        ├──────── SILVER — 3 MVs, typed + deduped + joined
        │           silver_bls_data (every series_id carries a human-readable
        │           series_title + sector/measure names)
        │           silver_bls_series 337 · silver_population 66 years
        └──────── GOLD — 3 MVs (dual-implemented)
                    gold_population_stats_2013_2018
                    gold_best_year_per_series (283 series)
                    gold_prs30006032_q01_vs_population (31 rows)
```

Materialized views (not streaming tables) because the sync script **replaces
files in place** — Auto Loader would miss same-path updates, while MVs re-read
current volume contents on every refresh. Full-recompute bronze refreshes are
fine at this data size (~6 MB); the trade-off and the scale-out alternative
are documented in PROCESS.md §8.

## Quickstart

```bash
# 1. Ingest (idempotent — re-runs download nothing when unchanged)
python src/ingestion/sync_bls_pr.py
python src/ingestion/sync_bls_pr.py --list-only        # inspect the remote index

# 2. Pipeline — trigger an update from the rearc_quest_pipeline UI, or:
databricks bundle deploy --target dev                  # via the DAB (below)

# 3. Tests — extra flags are needed under /Workspace (the mount can't host __pycache__)
python -m pytest tests/ -v --assert=plain -p no:cacheprovider
#        test_sync runs anywhere; test_gold needs an active Spark session
```

## Data sources

* **BLS** `https://download.bls.gov/pub/time.series/pr/` — 12 TAB-delimited,
  CRLF, space-padded flat files with embedded header rows. The file list is
discovered dynamically from the index page (no hardcoded names), so the same
script syncs any series directory via `--url`.
* **Population** — Data USA tesseract API (per current docs), falling back to
  the key-free World Bank `SP.POP.TOTL` indicators API. The raw payload is
  stored verbatim; the winning source is recorded in `_population_meta.json`
  and silver parses both payload shapes.

## Scenario playbook

Every scenario the pipeline can encounter, and how the system responds:

| # | Scenario | System response |
| --- | --- | --- |
| 1 | BLS publishes a **new file** in the directory | Index discovery finds it (no hardcoded names); downloaded, added to manifest; appears on the next bronze refresh. A new *data* file feeds an existing MV; a brand-new *kind* of file would need a new bronze MV (deliberate explicitness). |
| 2 | BLS **updates a file in place** (monthly refresh) | Manifest sees size/mtime change → atomic re-download (`.part` + rename); MV refresh re-reads the current file contents — this is exactly why MVs, not streaming tables. |
| 3 | BLS **removes a file** | `plan_sync` marks it deleted; local copy removed, manifest pruned (only files this script tracks). |
| 4 | **Nothing changed** upstream | Zero downloads (manifest skip); population skipped via sha256. Re-runs are free. |
| 5 | BLS returns **HTTP 403** | Raised as an actionable `SyncError` — BLS requires an identifying User-Agent, which the script always sends. |
| 6 | **Network flake** mid-download | Retry with backoff (1/2/4 s); atomic replace means no half-written files ever become visible; per-file failures don't block other files. |
| 7 | **Data USA API is down** (observed: ClickHouse disk-full, HTTP 500) | Automatic fallback to World Bank; source + URL + sha256 recorded in `_population_meta.json`. Silver parses both shapes. |
| 8 | Data USA **recovers** | No code change: the next run stores the datausa payload; silver's dual-shape parser handles it. |
| 9 | BLS data row has a **missing value** (`-`) | `TRY_CAST` → NULL → dropped by the silver `valid_observation` DROP expectation. |
| 10 | **Header/blank rows** inside flat files | Dropped by bronze format constraints (year regex, code-castable filters) — e.g. 1 header row dropped from `pr.data.0.Current`. |
| 11 | Population payload is **empty/not JSON** | `bronze_population.payload_present` FAIL expectation stops the update before bad data propagates. |
| 12 | The **2013-2018 window no longer has 6 years** (source drift) | `gold_population_stats_2013_2018.six_years_expected` FAIL expectation fails the update — a hard validation gate, never silent drift. |
| 13 | **New BLS year arrives before population covers it** (e.g. 2026 Q01, population ends 2025) | Inner join drops the year (31 rows, not 32) — documented semantics; a LEFT JOIN variant would keep it with NULL population. |
| 14 | **Duplicate rows** in a source file | Silver dedupes to one row per series_id (dictionary) and per (series_id, year, period) (facts) via ROW_NUMBER windows. |
| 15 | **Unexpected period code** (e.g. Q05/M13/S02) | `silver_bls_data.valid_period` WARN expectation records it for review without failing the update. |
| 16 | Population **drifts out of historical trend** (corrupt payload, source switch) | DQ-01 control chart + mean band FAIL the update — no new version is published, consumers keep last good data, breach recorded in `docs/dq/`. |
| 17 | **Row volumes collapse or boom** (upstream drops a file, double-load) | DQ-01 row-volume bands (44–50k facts, 270–300 series, 30–35 PRS rows) FAIL the update — stop-the-line. |

## Data quality (DQ-01)

**Bronze → Silver** general checks (null/format/sanity) — all live in the silver DDL:

| Dataset | Check | Action |
| --- | --- | --- |
| silver_bls_series | `valid_series_id` — `^PRS[0-9]+$` (drops embedded header) | DROP |
| silver_bls_series | `valid_title` — non-empty human-readable title | WARN |
| silver_bls_data | `valid_observation` — series_id/year 1900–2100/period/value not null | DROP |
| silver_bls_data | `valid_period` — quarter/month/semiannual code regex | WARN |
| silver_bls_data | `labelled` — every row resolved to a series dictionary entry | WARN |
| silver_population | `valid_year` / `valid_population` — year 1900–2100, population > 0 | DROP |

**Silver → Gold** trend-integrity control — `gold_dq_01_trend_controls` computes one
control row per refresh: a population YoY control chart (mean ± 3σ over the full
history; the single >3σ year, 2021, is the known COVID dip so the gate tolerates ≤1),
the 2013–2018 mean band (±2%), and row-volume bands. **Every gate is
`ON VIOLATION FAIL UPDATE`: out-of-trend data fails the update, no new version is
published, and consumers keep the last known-good data** — plus matching band
expectations sit directly on the three Gold views. Results are recorded in
`docs/dq/DQ-01_results.md` after each run, and `tests/test_dq_01_controls.py`
asserts the same bands.

## Self-serve analytics

`REARC Gold Overview.lvdash.json` is an AI/BI (Lakeview) dashboard for
non-technical stakeholders, over the Gold layer only: population/series KPIs,
the PRS30006032 Q01 trend vs US population on a dual axis, top-10 and
searchable all-series tables, and the DQ-01 control panel. It is deployed with
the bundle (resource `rearc_gold_overview`, warehouse via `sql_warehouse`).

## Governance

`docs/policies/gold_readonly_grants.sql` grants a read-only analyst group SELECT
on the four Gold materialized views plus USE on catalog/schema — bronze/silver
stay engineering-only and no write privileges are granted anywhere. Review
the group name, then run the script as a catalog owner/metastore admin.

## CI/CD

`.github/workflows/ci.yml` runs on every PR: the pure-logic unit tests plus
`bundle validate --strict` for the dev AND prod targets. On pushes to main it
re-validates both targets and deploys prod through a gated GitHub
`production` environment (add required reviewers there for a promotion
approval). The workflow authenticates as a service principal via repo secrets
`DATABRICKS_HOST` / `DATABRICKS_TOKEN`; prod resources run as that principal
(`run_as_sp` variable in `databricks.yml`).

One-time setup (user actions): create the service principal and its token,
add the two repo secrets, set the SP display name in `run_as_sp`, push the
repo to GitHub, and create the `production` environment with reviewers.

## Testing

* `tests/test_sync_bls_pr.py` — pure-logic unit tests: index-entry parsing
  (files, parent dirs, off-site links, subdirectories), the four-state
  manifest diff (`plan_sync`: added/updated/unchanged/deleted), and the atomic
  manifest round-trip. No network needed.
* `tests/test_gold_outputs.py` — asserts the exact validated Gold values
  (mean 322,881,748.17; std dev 4,474,712.10; 283 best-year rows; 31 PRS
  rows 1995-2025 with spot-checked labels) **and** row-for-row equality
  between the PySpark alternative and the SQL views.
* Integration evidence (idempotence, update, deletion, atomicity) is recorded
  in PROCESS.md §10.

## Deployment

`databricks.yml` deploys the pipeline + a daily 07:00 America/New_York
refresh job via a Declarative Automation Bundle:

```bash
databricks bundle validate --target dev

databricks bundle deploy  --target dev
databricks bundle run rearc_quest_daily_refresh --target dev
```

The ingest step is pre-wired as a commented `python_file_task` on the job —
enable it once job compute is chosen (see comments in the YAML). The live
pipeline (`rearc_quest_pipeline`) reads its source from `src/pipelines/**`.

## Golden numbers (validated)

Independent pandas recomputation from the raw volume files matched the
pipeline on every query — mean 322,881,748.17, std dev 4,474,712.10 (n=6,
2013-2018); 283 best-year rows with 0 year/sum/title mismatches; 31 joined
rows with all values and populations equal. Details in PROCESS.md §6.
