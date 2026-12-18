# Control-M for Dynamics 365 Finance — Batch jobs (OData)

This runbook covers **internal D365 F&O batch jobs** (journal posting, revaluation, close routines) orchestrated from Control-M via the custom **D365BATCH** Application Integrator job type.

**Not for DMF file moves** — use job type **D365DMF** and [control-m-d365-finance-dmf-entra-service-principal.md](control-m-d365-finance-dmf-entra-service-principal.md).

Shared Entra + F&O app registration steps are the same for both job types.

## D365 vs DMF (quick reference)

| Term | Meaning | Control-M job type |
|------|---------|-------------------|
| **Dynamics 365 / D365** | Microsoft ERP/CRM suite (here: **Finance & Operations**) | — |
| **Batch job** | Background process defined in F&O (e.g. **Post journals**) | **D365BATCH** |
| **DMF** | Data Management Framework — bulk **import/export** packages | **D365DMF** |

## Architecture

```mermaid
sequenceDiagram
  participant CTM as ControlM_D365BATCH
  participant Entra as login.microsoftonline.com
  participant FO as D365_FO_OData

  CTM->>Entra: client_credentials scope envUrl/.default
  Entra-->>CTM: access_token
  CTM->>FO: POST SetBatchJobToWaiting
  FO-->>CTM: IsSuccess
  loop Poll
    CTM->>FO: GET BatchJobs(batchJobId)
    FO-->>CTM: Status Waiting Executing or Ended
  end
```

## Prepare the batch job in D365 (example: journal posting)

1. **General ledger → Journal entries → Post journals** — configure batch with **Late selection** so open journals are picked up at run time.
2. **Do not** rely on D365 recurrence for Control-M–driven jobs; leave the job in a **terminal** state between runs (`Ended`, `Error`, or `Canceled`) when using [SetBatchJobToWaiting](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/sysadmin/batch-odata-api).
3. Note the numeric **Batch job ID** from **System administration → Inquiries → Batch jobs**.
4. Ensure the job’s **batch group** is assigned to an active batch server.

### Error handling (finance)

Set batch error handling to **Throw error** if Control-M must fail when any journal fails, or **Transfer errors** if partial success is acceptable. An **Ended** status can still hide line-level failures when using transfer mode.

## Control-M job parameters

| Field | Description |
|-------|-------------|
| `batch_job_id` | Numeric D365 batch job ID |
| `status_polling_frequency` | Seconds between OData polls |
| `failure_tolerance` | Max poll failures / timeout semantics per AI Designer |
| `enable_manual_abort` | Set `1` to expose post-step `SetBatchJobToCancelling` (optional) |

### Job example (Automation API)

```json
{
  "Type": "Job:ApplicationIntegrator:D365BATCH12182026",
  "ConnectionProfile": "D365FO_SERVPRINC",
  "Description": "Post journals batch",
  "Variables": [
    { "batch_job_id": "5637144576" },
    { "status_polling_frequency": "30" },
    { "failure_tolerance": "120" },
    { "enable_manual_abort": "0" }
  ]
}
```

See [integrations/dynamics365-finance/control-m/examples/application-integrator-d365batch-post-journals.json](../integrations/dynamics365-finance/control-m/examples/application-integrator-d365batch-post-journals.json).

## OData contract (REST / JSON)

| Step | Method | Path |
|------|--------|------|
| Trigger | POST | `/data/BatchJobs/Microsoft.Dynamics.DataEntities.SetBatchJobToWaiting` |
| Poll | GET | `/data/BatchJobs({{batch_job_id}})` — JSON path `$.Status` |
| Abort (optional) | POST | `/data/BatchJobs/Microsoft.Dynamics.DataEntities.SetBatchJobToCancelling` |

**Poll semantics**

| `Status` | Plugin behavior |
|----------|-----------------|
| `Waiting`, `Executing`, `Cancelling` | Keep polling |
| `Ended` | Job OK |
| `Error`, `Canceled` | Job not OK |

**Trigger:** HTTP 200 with `IsSuccess` = `false` usually means the job is already running or in **Withhold** — fail fast and investigate in F&O.

## Authentication (Control-M 9.0.22+)

You can configure **OAuth 2.0 client credentials** on the Application Integrator **connection profile** (grant type Client Credentials, scope `{{environment_url}}/.default`). Application Integrator injects the bearer token and refreshes on long runs.

The shipped **D365BATCH** template still includes an IFADF-style **pre-execute** token step for portability. Disable the pre-execute op in AI Designer when the connection profile owns OAuth, and remove manual `Authorization` headers from steps if your AI version adds them automatically.

## Validation before Control-M

```bash
cd integrations/dynamics365-finance
export TENANT_ID=... CLIENT_ID=... CLIENT_SECRET=...
export D365_ENVIRONMENT_URL=https://<env>.operations.dynamics.com
export D365_BATCH_JOB_ID=<numeric-id>
./scripts/validate-service-principal.sh
```

Postman: batch requests under [integrations/dynamics365-finance/postman/](../integrations/dynamics365-finance/postman/README.md).

## Business events (optional)

Instead of polling, you can subscribe to **Batch job finished** / **Batch job failed** business events for monitoring; Control-M still needs a trigger step unless you only use events for downstream dependencies.

## References

- [Batch OData API](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/sysadmin/batch-odata-api)
- [DMF runbook](control-m-d365-finance-dmf-entra-service-principal.md)