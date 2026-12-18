# Dynamics 365 Finance — Control-M (two job types)

Custom **Application Integrator** plugins for **Dynamics 365 Finance & Operations** (D365 F&O). **D365** and **Dynamics 365** are the same product; this integration targets the **ERP (Finance)** cloud environment.

| Job type | App ID | Use when |
|----------|--------|----------|
| **D365 Finance Batch Job** | `D365BATCH12182026` | Internal F&O **batch jobs** (journal posting, revaluation, close) via [Batch OData](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/sysadmin/batch-odata-api) |
| **D365 Finance DMF Package** | `D365DMF12172026` | **DMF** bulk **import/export** via [package REST API](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/data-management-api) |

**DMF** (Data Management Framework) is the bulk data **loading dock** inside D365 — not the same as SysAdmin **batch jobs**. Use **two job types** in Control-M; do not use `SetBatchJobToWaiting` for DMF package runs.

### DMF vs Recurring Integrations API

This repo’s **D365DMF** job type implements the **package OData** actions (`ImportFromPackageAsync`, `ExportToPackage`). Microsoft’s **Recurring integrations** API (`/api/connector/enqueue` / `dequeue` for file-based recurring data jobs) is a different path — use that when finance publishes **recurring data jobs** in DMF, not pre-staged packages. Package API fits Control-M when scheduling is **outside** D365 and packages are already in DMF storage.

## Documentation

| Topic | Doc |
|-------|-----|
| Shared Entra + F&O setup | [docs/control-m-d365-finance-dmf-entra-service-principal.md](../../docs/control-m-d365-finance-dmf-entra-service-principal.md) |
| Batch jobs (journal posting) | [docs/control-m-d365-finance-batch-odata.md](../../docs/control-m-d365-finance-batch-odata.md) |
| Architecture patterns | [docs/CONTROL-M-INTEGRATION-ARCHITECTURE.md](../../docs/CONTROL-M-INTEGRATION-ARCHITECTURE.md) |

**Control-M 9.0.22+:** You may use **OAuth 2.0 client credentials** on the connection profile (scope `https://<env>.operations.dynamics.com/.default`) and disable the template pre-execute token step. Templates include IFADF pre-exec for older AI layouts.

## Validate credentials

```bash
export TENANT_ID="<tenant-guid>"
export CLIENT_ID="<application-client-id>"
export CLIENT_SECRET="<from-vault>"
export D365_ENVIRONMENT_URL="https://<env>.operations.dynamics.com"
./scripts/validate-service-principal.sh
# Optional batch: export D365_BATCH_JOB_ID=<numeric-id>
# Optional DMF: DMF_EXECUTION_ID or import/export vars — see script
```

## Postman

[postman/README.md](postman/README.md) — collections **control-m-d365-batch** and **control-m-d365-dmf**.

## Quick start (mock)

```bash
cd integrations/dynamics365-finance
pip install -e .
./scripts/ctm-d365batch-run-scenario.sh batch-ok
./scripts/ctm-d365dmf-run-scenario.sh import-ok
```

## Build / EM import

[BUILD.md](BUILD.md) — produces `dist/IFD365BATCH.0.1.00.zip` and `dist/IFD365DMF.0.1.00.zip`.

Shared connection profile example: [control-m/examples/connection-profile-d365fo-shared.json](control-m/examples/connection-profile-d365fo-shared.json).

## D365BATCH flow

1. `POST .../SetBatchJobToWaiting` with `batchJobId`
2. Verify `IsSuccess` (fail if job is Withhold / already running)
3. `GET .../BatchJobs({id})` — poll `Status` until `Ended` (OK) or `Error` / `Canceled` (not OK)

Prepare jobs in F&O without D365 recurrence; keep terminal state between Control-M runs. See batch runbook for journal posting and batch group/server checks.

## D365DMF flow

1. `ImportFromPackageAsync` or `ExportToPackage`
2. `GetExecutionSummaryStatus` until `Succeeded` / failure states
3. Optional post-step `GetExportedPackageUrl` when `fetch_export_package_url=1` and `Operation=Export`

v1 import expects `packageUrl` already in DMF blob storage (`GetAzureWriteUrl` + PUT documented in Postman/runbook, not in-plugin).