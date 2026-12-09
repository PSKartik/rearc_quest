# DQ-04 Bronze pipeline validation

Machine-readable index of the live Bronze evidence for `rearc_quest`, verified
2026-12-09 by SQL over the published materialized views and a live no-change sync
rerun (see `dq03_landing_sync_nochange_validation.csv`). Contains no credentials.

## Pipeline identity

| Field | Value |
| --- | --- |
| Pipeline | `rearc_quest_pipeline`, id `13048729-f9c6-48fb-bf16-4a2a94d08b84` |
| Run-as identity | `karthik.pandithar32@gmail.com` |
| Last full update | `98e0ce90` — COMPLETED; last dry run `fdc4d87c` — COMPLETED |
| Bronze datasets | 10 materialized views, one SQL file each under `src/pipelines/bronze/` |

## Displayed Bronze table counts (re-verified by COUNT(*) 2026-12-09)

| Materialized view | Rows | Content |
| --- | --- | --- |
| bronze_pr_data | 46,280 | raw observation strings from `pr.data.0.Current` (header row dropped by format constraints) |
| bronze_pr_series | 338 | series dictionary incl. the embedded header row (dropped at Silver) |
| bronze_pr_class / measure / sector / duration / period / seasonal / footnote | 3 / 23 / 7 / 5 / 6 / 3 / 2 | code lookups |
| bronze_population | 1 | verbatim population payload (payload_present FAIL gate) |

## Expectations on Bronze (stop-the-line)

- `payload_present` on `bronze_population` — FAIL UPDATE if the payload is empty/not
  JSON, stopping the update before bad data propagates (playbook #11).
- Bronze format constraints drop embedded header/blank rows at parse time
  (playbook #10) — e.g. the header row of `pr.data.0.Current`.

## Source-to-Bronze reconciliation

- Landing volume holds 12 BLS flat files as-downloaded (TAB, CRLF, space-padded);
  Bronze re-reads current volume contents on every MV refresh (in-place file
  replacement is why MVs, not streaming tables — PROCESS.md §8).
- All Bronze counts are stable across the 2026-12-09 no-change sync rerun
  (0 added / 0 updated / 12 unchanged / 0 deleted).

## Referenced artifact digest

| File | SHA-256 |
| --- | --- |
| `docs/dq/DQ-01_results.md` | `6e09b8f2e146360f1502aaa92fd785c551e17653a4fc8f86ca4d45e37d260ab0` |

Screenshot-proven state: the pipeline update history page shows update `98e0ce90`
COMPLETED with Bronze flow progress; the live pipeline page for id
`13048729-f9c6-48fb-bf16-4a2a94d08b84` is the primary reviewer-facing evidence.
