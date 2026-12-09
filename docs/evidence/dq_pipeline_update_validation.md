# DQ-01 Pipeline update validation

Machine-readable index of the live pipeline evidence for `rearc_quest`. All values
below were read from the platform (pipeline API + event history) and re-verified by
SQL on 2026-12-09. Contains no credentials.

## Pipeline identity

| Field | Value |
| --- | --- |
| Production pipeline | `rearc_quest_pipeline`, id `13048729-f9c6-48fb-bf16-4a2a94d08b84` |
| Run-as identity | `karthik.pandithar32@gmail.com` (user identity, not a shared credential) |
| Source of truth | `src/pipelines/{bronze,silver,gold}/*.sql`, 17 datasets (10 bronze, 3 silver, 4 gold) |
| Last full update | `98e0ce90` — **COMPLETED** (recorded in `docs/dq/DQ-01_results.md`, ALL CONTROLS PASS) |
| Last dry run | `fdc4d87c` — **COMPLETED** |
| Bundle dev pipeline | `255e71f2-d8d0-445d-964e-147ba7e05e02` (development mode, IDLE, intentionally never run so the sandbox cannot touch published tables) |

## DQ-01 fail-stop gates (all `ON VIOLATION FAIL UPDATE`)

| Gate | Observed | Band | Status |
| --- | --- | --- | --- |
| Population YoY out-of-trend years | 1 (2021, known COVID dip) | ≤ 1 | PASS |
| Mean population 2013–2018 | 322,881,748.17 | 316M–330M | PASS |
| silver_bls_data rows | 46,280 | 44k–50k | PASS |
| gold_best_year_per_series rows | 283 | 270–300 | PASS |
| gold_prs30006032_q01_vs_population rows | 31 | 30–35 | PASS |

On any breach the update fails, no new version is published, and consumers keep the
last known-good data. Calibration: YoY growth mean 0.00986, σ 0.00262, 3σ band
[0.00201, 0.01771]; the single out-of-trend year 2021 (YoY 0.00157) is tolerated.

## Cross-checks

- Row counts reconciled independently per layer — see `dq_medallion_row_counts.csv`
  (silver_bls_data 46,280 == bronze_pr_data 46,280; control row equals all three).
- Unit tests assert the same bands without touching UC: `tests/test_dq_01_controls.py`
  (4 tests) among 13 tests total — see the evidence index README.

## Referenced artifacts and SHA-256 digests

| File | SHA-256 |
| --- | --- |
| `docs/dq/DQ-01_results.md` | `6e09b8f2e146360f1502aaa92fd785c551e17653a4fc8f86ca4d45e37d260ab0` |
| `docs/policies/gold_readonly_grants.sql` | `eb489cc42c88e2609a2b1de606c26e48d3401f3fb3e2ee77f2be4266cb93aa83` |

Screenshot-proven state: the pipeline update history page shows update `98e0ce90`
COMPLETED; reviewer-facing primary evidence is the live pipeline page for id
`13048729-f9c6-48fb-bf16-4a2a94d08b84` plus `docs/dq/DQ-01_results.md`.
