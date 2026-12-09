# DQ-02 Declarative Automation Bundle deployment validation

Machine-readable record of the live bundle evidence for `rearc_quest`, captured
2026-12-09 via authenticated `databricks bundle validate` / `bundle deploy` runs.
Contains no credentials.

## Validation (pre-deployment checks)

| Check | Result |
| --- | --- |
| `bundle validate --strict --target dev` | PASS |
| `bundle validate --strict --target prod` | PASS (prod run_as service principal `${var.run_as_sp}`, default `rearc_ci_deployer`) |
| Unit tests (pure logic, no UC) | 13/13 PASS — `test_sync_bls_pr.py` 6, `test_gold_outputs.py` 3, `test_dq_01_controls.py` 4 |

## Deployments

| Step | Result |
| --- | --- |
| Dev deploy v1 | 6 resources created: dashboard `rearc_gold_overview` (id `01f1f3b40346184a89454590e02fdba2`), pipeline `rearc_quest_pipeline` (id `255e71f2-d8d0-445d-964e-147ba7e05e02`, development mode), job `rearc_quest_daily_refresh` (paused per dev preset) |
| Dev deploy v2 | dashboard + pipeline updated in place: 0 created, 2 changed, 4 unchanged — dashboard chart fixes synced |
| Deployment URL | https://dbc-118db49d-674c.cloud.databricks.com/deployments/2801397951010180?version=2 |
| Prod deploy | Intentionally NOT executed: gated on service-principal creation + GitHub `production` environment with reviewers |

## Review-driven corrections (contained, committed)

1. Service-principal permission moved from top-level to the `prod` target only —
   the not-yet-created SP blocked dev deploys with 404 RESOURCE_DOES_NOT_EXIST (commit `28fc3e2`).
2. Governance scripts folder renamed `governance/` → `docs/policies/` after the
   folder name was mistaken for live access policy (commit `b897981`).
3. `.gitignore` added; regenerable pytest/pycache artifacts removed (commit `40e1edb`).

## Explicit boundary (resources outside bundle state)

The production pipeline `13048729-f9c6-48fb-bf16-4a2a94d08b84` and its 17 published
materialized views, the SQL warehouse (`6eb545e23ee51a8c`), user identities, and
Unity Catalog grants are NOT managed by bundle state. Prod handover for the
published tables is the documented "move tables between pipelines" flow or pointing
the job at the existing pipeline (see README).

## Referenced artifact digest

| File | SHA-256 |
| --- | --- |
| `REARC Gold Overview.lvdash.json` | `27ccf506ea23a94e42ac011d1e2da03423090cdbdfd907e60f078477c0ff9bc0` |
