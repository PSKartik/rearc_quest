# Screenshot capture checklist — REARC quest review evidence

Save every screenshot into this folder (`docs/screenshots/`) using the exact file
names below, then commit — they ship with the repo so reviewers see them even
without workspace access. `three_questions_expected_output.md` holds the exact
values each output screenshot must match (also mirrored in `docs/evidence/`).

## A. Pipeline (2 shots)

1. `01_pipeline_graph.png` — rearc_quest_pipeline (id `13048729-f9c6-48fb-bf16-4a2a94d08b84`)
   → **Graph** view. Must show: the full bronze → silver → gold DAG (17 datasets)
   and the top banner of update `98e0ce90` COMPLETED. If the page opens on an older
   run, pick that update from the update history.
2. `02_pipeline_update_history.png` — the same page's **Update history** list.
   Must show: update `98e0ce90` with status COMPLETED (full refresh) and dry run
   `fdc4d87c` COMPLETED, with run-as `karthik.pandithar32@gmail.com` visible.

## B. Tables (4 shots, Catalog Explorer)

3. `03_schema_tables.png` — Catalog Explorer → `main` → `rearc_quest` schema.
   Must show: all 17 tables (10 bronze, 3 silver, 4 gold) + volume `raw_landing`.
4. `04_bronze_silver_details.png` — open `bronze_pr_data` → **Details** tab.
   Must show: Row count 46,280 (scroll to the stats section). Optionally repeat
   for `silver_bls_data` (46,280) in the same shot or a second file
   `04b_silver_bls_data_details.png`.
5. `05_gold_tables_grid.png` — the Details tabs of the four gold tables:
   `gold_population_stats_2013_2018` (1), `gold_best_year_per_series` (283),
   `gold_prs30006032_q01_vs_population` (31), `gold_dq_01_trend_controls` (1).
   Three separate shots are fine if one frame can't fit them.
6. `06_volume_files.png` — the `raw_landing` volume file list: 12 BLS flat files
   + `population_raw.json` + `_sync_manifest.json` + `_population_meta.json`.

## C. Outputs of the three questions (3–4 shots, SQL editor on the warehouse)

7. `07_q1_population_stats.png` — run
   `SELECT * FROM main.rearc_quest.gold_population_stats_2013_2018`
   → exactly 1 row. Expected values are in `three_questions_expected_output.md`.
8. `08_q2_best_year.png` — run
   `SELECT COUNT(*) AS series_count FROM main.rearc_quest.gold_best_year_per_series`
   (→ 283) and, in a second statement or second shot,
   `SELECT * FROM main.rearc_quest.gold_best_year_per_series ORDER BY quarterly_sum DESC LIMIT 10`
   (`08b_q2_best_year_top10.png`).
9. `09_q3_q01_vs_population.png` — run
   `SELECT * FROM main.rearc_quest.gold_prs30006032_q01_vs_population ORDER BY year`
   → 31 rows, 1995–2025, all population_source = worldbank. All 31 expected rows
   are in `three_questions_expected_output.md`.

## D. Cross-implementation + controls (2 shots)

10. `10_pyspark_alternatives.png` — a notebook cell importing
    `src/analysis/gold_pyspark_alternatives.py` and `show()`-ing the three
    functions (the file's `__main__` block prints exactly these), proving the
    PySpark implementation returns the same values as the SQL views.
11. `11_dq01_control_row.png` — run
    `SELECT * FROM main.rearc_quest.gold_dq_01_trend_controls`
    → 1 row, population_yoy_out_of_trend = 1, all five gates PASS.

## E. Self-serve dashboard (1 shot)

12. `12_dashboard.png` — the published **REARC Gold Overview** dashboard page:
    KPIs (322.9M / 283 / -0.6), the Q01-vs-population dual-axis line, the top-10
    bar, and the DQ controls table all visible in one frame.

## F. Deployment (1 shot)

13. `13_dev_deployment.png` — the bundle deployment page showing deployment
    version 2 (resources: [dev] dashboard, [dev] pipeline, [dev] job).

Minimum viable set if time is short: **1, 2, 3, 5, 7, 8b, 9, 12**.
