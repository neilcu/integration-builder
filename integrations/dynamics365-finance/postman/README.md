# Dynamics 365 Finance — Postman (Entra + OData)

Postman v3 YAML for the two Control-M job types in this folder.

## Collections

| Folder | Job type | Requests |
|--------|----------|----------|
| `collections/control-m-d365-batch/` | **D365BATCH** | Token, `SetBatchJobToWaiting`, `GET BatchJobs` |
| `collections/control-m-d365-dmf/` | **D365DMF** | Token, import/export package, execution status, `GetExportedPackageUrl` |

## Environments

- **Control-M D365 Batch** — `batch_job_id` + shared Entra / environment URL
- **Control-M D365 DMF** — DMF project, package URL/name, `execution_id`

Import collections and the matching environment; set secrets only in Postman.

## Related

- [validate-service-principal.sh](../scripts/validate-service-principal.sh)
- [Batch runbook](../../../docs/control-m-d365-finance-batch-odata.md)
- [DMF runbook](../../../docs/control-m-d365-finance-dmf-entra-service-principal.md)