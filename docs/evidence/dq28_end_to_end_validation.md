# DQ-28 End-to-end validation

Machine-readable gate index for `rearc_quest`, 2026-12-09. Each gate points at the
specific evidence file holding the exact values. Contains no credentials.

| Gate | Evidence file | Status |
| --- | --- | --- |
| Landing ingestion (idempotent, manifest-driven, live rerun) | `dq03_landing_sync_nochange_validation.csv` | PASS |
| Bronze pipeline (counts, expectations, source reconciliation) | `dq04_bronze_pipeline_validation.md` | PASS |
| Silver series + population (dedup, patterns, coverage) | `dq05_silver_validation.md` | PASS |
| Bronze→Silver quality reconciliation (zero exceptions) | `dq06_bronze_to_silver_quality_validation.csv` | PASS |
| DQ-01 fail-stop trend & volume controls | `dq01_trend_controls_validation.csv` + `docs/dq/DQ-01_results.md` | PASS |
| Gold SQL vs PySpark cross-implementation (zero mismatches) | `dq07_gold_cross_implementation_validation.csv` | PASS |
| Gold row-count reconciliation (17 MVs, 4 invariants) | `dq_medallion_row_counts.csv` | PASS |
| Stakeholder self-serve dashboard (widgets + render) | `dq_dashboard_widget_validation.csv` | PASS |
| Unit-test parity (same bands, no UC) | 13/13 PASS — `pytest tests/ --assert=plain -p no:cacheprovider` | PASS |
| Access-control audit (least privilege) | `dq_access_control_audit.csv` | PASS (zero grants beyond default BROWSE) |
| Analyst grants applied | `dq_access_control_audit.csv` (NOT_APPLIED) | PENDING — principal decision open (script ready at `docs/policies/gold_readonly_grants.sql`) |
| Bundle validate + dev deploy | `dq_bundle_deployment_validation.md` (deployment version 2) | PASS |
| Bundle prod deploy | `dq_bundle_deployment_validation.md` | PENDING — gated on service principal + GitHub `production` environment (by design) |
| GitHub push (11+ commits ready) | repo `/Workspace/Users/karthik.pandithar32@gmail.com/rearc_quest` | PENDING — repo creation + credential link are user actions |
| Cost gate | serverless SQL warehouse `6eb545e23ee51a8c` only; dev job paused; dev pipeline IDLE; no always-on compute | PASS |
| Privacy gate | no credentials, tokens, or contact-widget values in any evidence file; source APIs are public (BLS, Data USA/World Bank) | PASS |

## Explicit boundaries

- Silver population `source` records the last **published** refresh (worldbank); the
  live landing payload is now datausa — documented in `dq03`/`dq05`, not a defect.
- Q05 annual-average rows stay in Silver with a WARN expectation (playbook #15).
- The Gold Q01 view inner-joins population: a 2026 observation would drop until
  population covers it (playbook #13) — documented semantics, not a defect.
- Bundle prod deploy intentionally deferred until the run identity exists.
