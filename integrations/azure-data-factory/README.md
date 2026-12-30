# Azure Data Factory — Control-M prerequisites

Azure-side setup for **Control-M for Azure Data Factory** using a **service principal** (Entra app registration + client secret). Control-M plugin and job definitions are configured in EM/SaaS separately.

## Documentation

Full walkthrough: [docs/control-m-azure-adf-entra-service-principal.md](../../docs/control-m-azure-adf-entra-service-principal.md)

## Validate credentials

```bash
export TENANT_ID="<tenant-guid>"
export CLIENT_ID="<application-client-id>"
export CLIENT_SECRET="<from-vault>"
# Optional RBAC + pipeline smoke:
export AZURE_SUBSCRIPTION_ID="<subscription-guid>"
export ADF_RESOURCE_GROUP="<rg>"
export ADF_FACTORY_NAME="<factory>"
export ADF_PIPELINE_NAME="<pipeline>"
./scripts/validate-service-principal.sh
```

Requires `curl`. Optional pipeline step requires [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) (`az`) logged out or willing to switch context.

## Postman

[postman/README.md](postman/README.md) — token and pipeline createRun requests (v3 YAML). Use environment variables for secrets; do not commit values.

## Related

- [CONTROL-M-INTEGRATION-ARCHITECTURE.md](../../docs/CONTROL-M-INTEGRATION-ARCHITECTURE.md) — IFADF OAuth pattern
- BMC plugin ID: **ADF062021**