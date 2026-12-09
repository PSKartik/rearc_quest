# Machine-readable validation evidence — REARC quest

These exports preserve the exact result values verified against the live Databricks
platform on 2026-12-09 (SQL over Unity Catalog, the dashboard editor's query-result
runner, and authenticated `bundle validate`/`deploy` runs). They contain no
credentials and no contact-widget values.

The screenshot captured during validation (`dashboard_01f1f3b1c4d71fc4b8c8709e7e7d5339_overview.png`,
render `visibleErrors = 0`) is the reviewer-facing visual evidence for the dashboard;
these exports support exact value inspection. The live pipeline page and the
deployment-version URL are the primary reviewer-facing evidence for the pipeline and
bundle (linked in the two markdown files).

## DQ-01 Trend & volume controls (fail-stop gates)

`dq01_trend_controls_validation.csv`: all five `ON VIOLATION FAIL UPDATE` gates with
observed values, bands, and PASS status, plus the 3σ calibration. Cross-recorded in
`docs/dq/DQ-01_results.md`.

## Medallion row-count reconciliation

`dq_medallion_row_counts.csv`: independent `COUNT(*)` over all 17 materialized views
(10 bronze, 3 silver, 4 gold) with four reconciliation invariants — the Silver fact
table equals the Bronze fact table and the control row, and every Gold count equals
its control-view counterpart.

## Dashboard (stakeholder self-serve) validation

`dq_dashboard_widget_validation.csv`: per-widget status for all 8 widgets (7 data
widgets SUCCESS, 1 text widget NO_QUERY by design), rows returned, and key values —
each cross-checked against the Gold control row (population mean 322,881,748.17;
283 series; latest 2025 Q01 −0.6).

## Access-control audit

`dq_access_control_audit.csv`: `SHOW GRANTS` audit of the catalog, schema, and
bronze/silver/gold tables — zero grants beyond the default `account users` BROWSE on
the catalog; bronze/silver untouched; the analyst grant script
(`docs/policies/gold_readonly_grants.sql`) is recorded honestly as **NOT_APPLIED**
(workspace-local group invisible to Unity Catalog; pending principal decision).

## DQ-01 Pipeline update validation

`dq_pipeline_update_validation.md`: indexes the pipeline id and run-as identity, the
completed full update (`98e0ce90`) and dry run (`fdc4d87c`), the five fail-stop
gates, independent row-count cross-checks, unit-test parity for the same bands, the
intentionally-never-run bundle dev pipeline, and SHA-256 digests of the referenced
artifacts.

## DQ-02 Bundle deployment validation

`dq_bundle_deployment_validation.md`: indexes strict validation of both targets,
13/13 unit tests, the two dev deployments (v1 created 6 resources; v2 synced 2) with
the deployment-version URL, the intentionally deferred prod deploy with its gating,
three review-driven corrections with their commit ids, and the explicit boundary of
resources outside bundle state.

## Test-suite parity

13/13 tests pass (`pytest tests/ --assert=plain -p no:cacheprovider`): 6 ingestion,
3 gold-output, 4 DQ-01 control — the same bands the pipeline enforces, asserted
without touching Unity Catalog.

## Honest status summary

| Area | Status |
| --- | --- |
| Pipeline + DQ-01 gates | PASS (update `98e0ce90` COMPLETED, all gates PASS) |
| Dashboard | PASS (7/7 data widgets SUCCESS, render clean) |
| Bundle dev deploy | PASS (deployment version 2) |
| Bundle prod deploy | PENDING (gated on SP + GitHub `production` environment, by design) |
| Analyst grants | PENDING (script ready; principal decision open) |
| GitHub push | PENDING (11+ commits ready; repo + credential are user actions) |
