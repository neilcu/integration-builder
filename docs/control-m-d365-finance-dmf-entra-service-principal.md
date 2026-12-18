# Control-M for Dynamics 365 Finance — DMF package (Entra service principal)

This runbook configures the **Microsoft half** of a **Control-M Application Integrator** job that triggers **Data management framework (DMF) package** import/export on **Dynamics 365 Finance & Operations** using a **service principal** (Microsoft Entra app registration + client secret). The custom plugin in this repo (`D365DMF`) obtains an OAuth2 **client credentials** token, then calls F&O **OData actions** on the environment URL.

**Internal F&O batch jobs** (e.g. journal posting) use a **separate** job type **D365BATCH** — see [control-m-d365-finance-batch-odata.md](control-m-d365-finance-batch-odata.md). **DMF** moves bulk data packages; **batch jobs** run F&O application logic already defined in **Batch jobs**.

**API style:** All integration here is **REST/OData v4 with JSON**, not SOAP.

For IFA patterns used in the plugin, see [CONTROL-M-INTEGRATION-ARCHITECTURE.md](CONTROL-M-INTEGRATION-ARCHITECTURE.md) (**IFADF** OAuth pre-execute, **IFAAF** submit + poll).

**Do not commit tenant IDs, client secrets, or environment URLs with secrets to git.** Store credentials in your vault and in the Control-M centralized connection profile only.

## Architecture

```mermaid
sequenceDiagram
  participant CTM as ControlM_Agent_D365DMF
  participant Entra as login.microsoftonline.com
  participant FO as D365_FO_OData

  CTM->>Entra: POST client_credentials scope envUrl/.default
  Entra-->>CTM: access_token
  alt Import
    CTM->>FO: ImportFromPackageAsync
  else Export
    CTM->>FO: ExportToPackage
  end
  FO-->>CTM: executionId
  loop Poll
    CTM->>FO: GetExecutionSummaryStatus
    FO-->>CTM: Executing or Succeeded or Failed
  end
```

## Prerequisites

| Requirement | Notes |
|-------------|--------|
| D365 F&O environment | Cloud URL e.g. `https://<name>.operations.dynamics.com` (no trailing slash) |
| DMF data projects | Pre-created **definition groups** for import/export; jobs reference `definitionGroupId` and `legalEntityId` |
| Microsoft Entra rights | Permission to create app registrations and client secrets |
| F&O admin | Permission to register apps under **System administration → Setup → Microsoft Entra applications** |
| Control-M (later) | Custom **D365DMF** Application Integrator plugin from [integrations/dynamics365-finance](../integrations/dynamics365-finance/README.md) |
| Agent network | Egress to `login.microsoftonline.com` and the F&O environment host |

**v1 scope:** Jobs assume import **package URL** is already in DMF-associated storage (`packageUrl`). Full upload flow (`GetAzureWriteUrl` + PUT) is documented in [Microsoft DMF package API](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/data-management-api) and in repo Postman for manual validation.

**Not in this job type:** [Recurring integrations](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/recurring-integrations) (`/api/connector/enqueue` / `dequeue`) — a different DMF integration path for file-based recurring data jobs configured inside D365.

**Control-M 9.0.22+:** Prefer **OAuth 2.0 client credentials** on the Application Integrator connection profile (scope `{{environment_url}}/.default`). You can disable the plugin’s pre-execute token step and rely on AI-managed tokens (including refresh on long polls).

---

## Step 1 — App registration

1. **Microsoft Entra ID** → **App registrations** → **New registration** (or use an existing integration app).
2. **Supported account types:** Single tenant (typical for finance automation).
3. Record **Application (client) ID** and **Directory (tenant) ID**.

---

## Step 2 — Client secret

1. **Certificates & secrets** → **Client secrets** → **New client secret**.
2. Description example: `Control-M-D365DMF-<environment>`.
3. Copy the secret **Value** at creation time into your secret manager.

---

## Step 3 — API permissions (Entra)

1. **API permissions** → **Add a permission** → **APIs my organization uses** → **Microsoft Dynamics ERP** (or search `Microsoft.ERP`).
2. Add **Application** permissions as required by your tenant, typically including:
   - **Access Dynamics AX data**
   - **Access Dynamics AX Custom Service** (if custom OData is used)
3. **Grant admin consent** when prompted.

If token requests fail with consent errors, work with your Entra administrator before changing F&O setup.

---

## Step 4 — Register app in Finance & Operations

1. In F&O: **System administration** → **Setup** → **Microsoft Entra applications**.
2. **New** row:
   - **Client ID:** application ID from Step 1
   - **Name:** e.g. `Control-M-DMF`
   - **User ID:** dedicated service account with security roles for DMF and the entities in your data projects (not a interactive user account when avoidable)

This list is the **access control list** for the client credentials flow. A valid Entra token alone is **not** enough without this row and correct user security.

---

## Step 5 — Collect identifiers for Control-M

| Control-M / job field | Where to find it |
|------------------------|------------------|
| **Tenant ID** | Entra app **Overview** |
| **Application ID** | Entra app **Overview** (client ID) |
| **Client Secret** | Secret value from Step 2 |
| **Environment URL** | F&O environment root URL |
| **Definition group ID** | DMF data project name |
| **Legal entity ID** | Company / legal entity code |
| **Package URL** (import) | Blob URL after upload (or from prior `GetAzureWriteUrl` flow) |
| **Package name** (export) | File name for exported package |

Connection profile defaults:

| Field | Default |
|-------|---------|
| **REST Login URL** | `login.microsoftonline.com` |
| **Token path** | `https://login.microsoftonline.com/{{tenant_id}}/oauth2/v2.0/token` |
| **OAuth scope** | `{{environment_url}}/.default` |

### Connection profile example (Application Integrator)

Use the same attribute names as your imported `D365DMF` job type in AI Designer. Example shape for Automation API / documentation:

```json
{
  "D365DMF_SERVPRINC": {
    "Type": "ConnectionProfile:ApplicationIntegrator:D365DMF12172026",
    "Tenant ID": "<tenant-guid>",
    "Application ID": "<application-client-id>",
    "Client Secret": "<from-vault>",
    "Environment URL": "https://<env>.operations.dynamics.com",
    "Connection Timeout": "120",
    "HTTP Codes": "503",
    "Rerun Interval": "10",
    "Attempt Reruns": "3",
    "Centralized": true
  }
}
```

### Job example — import (Automation API)

```json
{
  "Type": "Job:ApplicationIntegrator:D365DMF12172026",
  "ConnectionProfile": "D365DMF_SERVPRINC",
  "Operation": "Import",
  "Definition Group ID": "<dmf-data-project>",
  "Legal Entity ID": "<legal-entity>",
  "Package URL": "<package-blob-url>",
  "Execution ID": "",
  "Execute Import": "true",
  "Overwrite": "false",
  "Status Polling Frequency": "45",
  "Failure Tolerance": "3"
}
```

### Job example — export

```json
{
  "Type": "Job:ApplicationIntegrator:D365DMF12172026",
  "ConnectionProfile": "D365DMF_SERVPRINC",
  "Operation": "Export",
  "Definition Group ID": "<dmf-export-project>",
  "Legal Entity ID": "<legal-entity>",
  "Package Name": "<export-file-name>",
  "Execution ID": "",
  "Re Execute": "true",
  "Fetch Export Package URL": "1",
  "Status Polling Frequency": "45",
  "Failure Tolerance": "3"
}
```

Job variable `fetch_export_package_url` = `1` runs optional post-step **GetExportedPackageUrl** after a successful export poll.

See [integrations/dynamics365-finance/control-m/examples/](../integrations/dynamics365-finance/control-m/examples/) for additional samples.

---

## Step 6 — Validate auth (before Control-M)

```bash
cd integrations/dynamics365-finance
export TENANT_ID="<tenant-guid>"
export CLIENT_ID="<application-client-id>"
export CLIENT_SECRET="<secret-from-vault>"
export D365_ENVIRONMENT_URL="https://<env>.operations.dynamics.com"
# Optional — poll known job or submit test import/export (env-specific):
export DMF_DEFINITION_GROUP_ID="<project>"
export LEGAL_ENTITY_ID="<le>"
export DMF_EXECUTION_ID="<existing-job-id>"
./scripts/validate-service-principal.sh
```

Manual token request:

```bash
curl -s -X POST "https://login.microsoftonline.com/${TENANT_ID}/oauth2/v2.0/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "client_id=${CLIENT_ID}" \
  -d "client_secret=${CLIENT_SECRET}" \
  -d "grant_type=client_credentials" \
  -d "scope=${D365_ENVIRONMENT_URL}/.default"
```

Expect JSON containing `access_token`. Optional OData metadata check:

```bash
curl -s -H "Authorization: Bearer ${ACCESS_TOKEN}" \
  "${D365_ENVIRONMENT_URL}/data/\$metadata" | head
```

Postman: [integrations/dynamics365-finance/postman](../integrations/dynamics365-finance/postman/README.md).

---

## Step 7 — Control-M smoke test

1. Import plugin bundle from `integrations/dynamics365-finance/dist/IFD365DMF.0.1.00.zip` (see [BUILD.md](../integrations/dynamics365-finance/BUILD.md)).
2. Create centralized connection profile for **D365 Finance DMF Package**.
3. **Test connection** on an Agent with Application Integrator installed.
4. Submit one **Import** or **Export** job against a non-production legal entity; confirm **Ended OK** when DMF execution status is **Succeeded**.

---

## Execution status mapping

| DMF `GetExecutionSummaryStatus` | Plugin behavior |
|--------------------------------|-----------------|
| `Executing`, `NotRun`, `Unknown` | Continue polling |
| `Succeeded` | Job OK |
| `Failed`, `Canceled` | Job not OK |
| `PartiallySucceeded` | Job not OK (finance default; change in AI Designer if policy differs) |

---

## Secret rotation

1. Create a new client secret in Entra.
2. Update the Control-M connection profile.
3. Run `validate-service-principal.sh` and a short DMF job.
4. Remove the old secret in Entra.

---

## Troubleshooting

| Symptom | Likely cause |
|---------|----------------|
| Token OK, F&O `401` / `403` | Missing **Microsoft Entra applications** row or service user lacks DMF roles |
| `403` on DMF action | Wrong legal entity or definition group name |
| Import fails immediately | Invalid `packageUrl`, or parallel `ImportFromPackage` calls (Microsoft: do not call in parallel threads) |
| Poll never completes | Wrong `executionId`; job still `Executing` in DMF UI |
| Works in Postman, fails from Agent | Firewall, proxy, or stale connection profile secret |

---

## References

- [Data management package REST API](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/data-management-api)
- [Service endpoints and OAuth](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/services-home-page)
- [Control-M integration architecture](CONTROL-M-INTEGRATION-ARCHITECTURE.md)

---

## Operator checklist

- [ ] Client ID, tenant ID recorded; secret in vault
- [ ] Entra API permissions granted (admin consent)
- [ ] F&O **Microsoft Entra applications** row with service user
- [ ] Import/export DMF data projects documented
- [ ] `validate-service-principal.sh` token step succeeds
- [ ] Optional: Postman DMF action or status call succeeds
- [ ] Control-M connection profile test succeeds
- [ ] Control-M D365DMF job ends OK for smoke import/export