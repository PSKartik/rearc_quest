# DQ-05 Silver validation (series + population)

Machine-readable index of the live Silver evidence for `rearc_quest`, verified
2026-12-09 by SQL over `silver_bls_series`, `silver_bls_data`, and
`silver_population`. Contains no credentials.

## Silver series (validated 2026-12-09)

| Check | Observed | Gate / expectation | Result |
| --- | --- | --- | --- |
| silver_bls_series rows | 337 | deduped to one row per series_id | PASS |
| series_id pattern `^PRS[0-9]+$` | 337 of 337 | `valid_series_id` DROP (drops embedded header — bronze 338 → silver 337) | PASS |
| empty/NULL series titles downstream | 0 | `valid_title` WARN | PASS |
| silver_bls_data rows | 46,280 | == bronze_pr_data rows (no fact loss) | PASS |
| NULL observation values | 0 | `valid_observation` DROP (`TRY_CAST` of `-` sentinels) | PASS |
| duplicate (series_id, year, period) keys | 0 | ROW_NUMBER dedup window | PASS |
| distinct period codes | Q01–Q05 | `valid_period` WARN records Q05 (annual avg) for review without failing — playbook #15 | PASS |

## Silver population (validated 2026-12-09)

| Check | Observed | Gate | Result |
| --- | --- | --- | --- |
| silver_population rows | 66 | annual 1960–2025 | PASS |
| 2013–2018 coverage | 6 of 6 years | direct requirement of `gold_population_stats_2013_2018` | PASS |
| recorded source | `worldbank` | payload source recorded in `_population_meta.json`; dual-shape parser also handles `datausa` (see DQ-03 note) | PASS |

## Regression evidence for existing Silver outputs

All three Silver counts (337 / 46,280 / 66) are unchanged from the values published
by completed update `98e0ce90` and asserted by the unit suite
(`tests/test_gold_outputs.py`) and the DQ-01 row-volume bands
(44k–50k facts) — see `dq01_trend_controls_validation.csv`.

## Attribution limitation

`source` in silver_population records the payload provider (worldbank on the last
published refresh); the live landing payload has since switched to datausa. Silver
attribution therefore reflects the last published refresh, not the newest landing
byte — by design, until the next pipeline refresh.
