# Azure Data Factory — Postman (Entra + ARM)

Git-native **Postman v3** collection to validate the same OAuth and ARM calls the BMC ADF plugin uses before configuring Control-M.

## Import

1. In Postman, **Import** this folder or the files under `postman/collections/control-m-adf-azure/` and `postman/environments/Control-M ADF Azure.environment.yaml`.
2. Activate **Control-M ADF Azure** environment.

## Environment variables

| Variable | Purpose |
|----------|---------|
| `tenant_id` | Directory (tenant) ID |
| `client_id` | Application (client) ID |
| `client_secret` | Client secret **Value** (type: secret; never commit) |
| `subscription_id` | Azure subscription GUID |
| `resource_group` | Resource group containing ADF |
| `factory_name` | Data Factory name |
| `pipeline_name` | Pipeline for createRun smoke test |
| `arm_access_token` | Populated by **Get ARM access token** test script |

## Flow

1. Run **Get ARM access token** — stores `arm_access_token` from Entra v2 token endpoint.
2. Run **Pipeline createRun** — `POST` to `management.azure.com` (2018-06-01 API).

Optional: use `integrations/azure-data-factory/scripts/validate-service-principal.sh` for the same token step from a shell.

## Security

Keep `client_secret` empty in committed YAML; set locally in Postman or a private environment override.