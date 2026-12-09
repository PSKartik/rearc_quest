# DQ-01 — Trend & Volume Control Results

Control view: `main.rearc_quest.gold_dq_01_trend_controls` (source:
`src/pipelines/gold/gold_dq_01_trend_controls.sql`).

All five gates are `ON VIOLATION FAIL UPDATE`: when any control breaches its band,
the pipeline update fails, the bad version is **not published**, and downstream
consumers keep reading the last known-good data. Record the control row here
after each pipeline run so this file is the historical log of DQ-01 results.

## Run 2026-12-09 — pipeline update `98e0ce90` (COMPLETED) — **ALL CONTROLS PASS**

| Control | Value | Gate | Status |
| --- | --- | --- | --- |
| Population years outside 3σ YoY trend | 1 (2021, the known COVID-era growth dip) | ≤ 1 | ✅ PASS |
| Mean population 2013–2018 | 322,881,748.17 | 316,000,000 – 330,000,000 (±2% of validated level) | ✅ PASS |
| silver_bls_data row volume | 46,280 | 44,000 – 50,000 | ✅ PASS |
| gold_best_year_per_series row volume | 283 | 270 – 300 | ✅ PASS |
| gold_prs30006032_q01_vs_population row volume | 31 | 30 – 35 | ✅ PASS |

**Calibration (2026-12-09, from silver_population 1960–2025):** YoY growth mean
0.00986, σ 0.00262, 3σ band [0.00201, 0.01771]. The single out-of-trend year is
2021 (YoY 0.00157, COVID-era stagnation) — a genuine historical anomaly, so the
trend gate tolerates one; any *additional* out-of-trend year trips it.

## Row-level sanity bands (WARN, surfaced in expectation metrics)

| View | Band | Historical max observed |
| --- | --- | --- |
| gold_population_stats_2013_2018 | mean 316M–330M (FAIL UPDATE, hard gate) | 322,881,748.17 |
| gold_best_year_per_series | best_year 1990–2030, \|quarterly_sum\| < 150,000 | 95,020.74 |
| gold_prs30006032_q01_vs_population | year 1990–2030, \|q01_value\| < 100 | 21.0 |

## How to record the next run

Run the pipeline, then query the control view and append a new section:

    SELECT * FROM main.rearc_quest.gold_dq_01_trend_controls;

If a gate ever breaches: the update fails, the values above stop being refreshed,
the failure is visible in the pipeline event log (and `tests/test_dq_01_controls.py`
goes red) — investigate the source before re-enabling consumption.
