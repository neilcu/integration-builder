# Control-M for Azure Data Factory — Entra service principal setup

This runbook configures the **Azure half** of **Control-M for Azure Data Factory** when the Control-M Agent runs **on-premises or outside Azure** and authenticates with a **service principal** (Microsoft Entra app registration + client secret). Control-M obtains an OAuth2 **client credentials** token, then calls **Azure Resource Manager** (`management.azure.com`) to trigger and monitor pipelines.

For reusable IFA patterns in this repo, see [CONTROL-M-INTEGRATION-ARCHITECTURE.md](CONTROL-M-INTEGRATION-ARCHITECTURE.md) (BMC **IFADF** reference).

**Do not commit tenant IDs, client secrets, or subscription IDs to git.** Store secrets in your vault or in the Control-M centralized connection profile only.

## Architecture

```mermaid
sequenceDiagram
  participant CTM as ControlM_Agent_ADF_plugin
  participant Entra as login.microsoftonline.com
  participant ARM as management.azure.com
  participant ADF as Azure_Data_Factory

  CTM->>Entra: POST client_credentials
  Entra-->>CTM: access_token
  CTM->>ARM: pipelines createRun and monitor
  ARM->>ADF: Run pipeline
  ARM-->>CTM: run status
```

## Prerequisites

| Requirement | Notes |
|-------------|--------|
| Azure Data Factory | Factory and at least one pipeline for smoke testing |
| Microsoft Entra rights | Permission to create app registrations and client secrets (or use an app created by identity team) |
| Azure RBAC rights | Permission to assign roles on the resource group or Data Factory resource (e.g. Owner, User Access Administrator, or role assignment at scope) |
| Control-M (later) | ADF plugin **ADF062021** on the Agent; centralized connection profile ([BMC setup](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Azure_Data_Factory.htm)) |
| Agent network | Egress to `login.microsoftonline.com` and `management.azure.com` |

**Plugin note:** Use the **official BMC ADF plugin** for Helix / Control-M SaaS and supported self-hosted versions. The [community GitHub plugin](https://github.com/controlm/integrations-plugins-community-solutions/tree/master/101-data-integrations/azure/azure-data-factory) is **not** compatible with Helix Control-M.

---

## Step 1 — App registration (overview values)

1. Open **Microsoft Entra ID** → **App registrations** → your application.
2. On **Overview**, record:
   - **Application (client) ID** → Control-M **Application ID**
   - **Directory (tenant) ID** → Control-M **Tenant ID**

**Supported account types:** For automation in a single tenant, use **Accounts in this organizational directory only (Single tenant)**.

**Authentication:** For client credentials only, you typically **do not** need redirect URIs or public client flows.

---

## Step 2 — Client secret

1. **Certificates & secrets** → **Client secrets** → **New client secret**.
2. Description example: `Control-M-ADF-<environment>`.
3. Set expiry per your security policy and calendar rotation before expiry.
4. Copy the secret **Value** immediately (not the Secret ID). Store in your secret manager.

| Control-M field | Azure source |
|-----------------|--------------|
| **Client Secret** | Secret **Value** at creation time |

---

## Step 3 — API permissions

For application-only access to Data Factory through ARM:

1. **Azure RBAC** on the service principal (Step 6) is **required** and grants `createRun` / monitor.
2. Many tenants need **no** extra API permissions in the app registration; the token uses scope `https://management.azure.com/.default` and effective permissions come from role assignments.

If token requests return consent errors (e.g. `65001`):

1. **API permissions** → **Add a permission** → **APIs my organization uses** → **Azure Service Management**.
2. Add **Application** permission **user_impersonation** (or as shown in your tenant).
3. **Grant admin consent** for the organization.

Fix RBAC first; add API permissions only when Entra errors clearly require consent.

---

## Step 4 — Security group (optional)

Control-M does **not** require an Entra group. The connection profile uses **Application ID** and **Client Secret** directly.

Use a **security group** only when org policy requires RBAC through group membership:

1. **Entra ID** → **Groups** → create e.g. `grp-controlm-adf-contributors`.
2. Add the app’s **enterprise application** (service principal) as a member, **or** assign Azure RBAC to the group in IAM.

Otherwise assign RBAC **directly to the service principal** (recommended).

---

## Step 5 — Confirm enterprise application (service principal)

1. **Entra ID** → **Enterprise applications** → search for your app display name.
2. Open **Properties** and note **Object ID** (useful when searching members in **IAM**).

---

## Step 6 — RBAC on Data Factory

1. **Azure Portal** → **Resource groups** → resource group containing ADF (or open the **Data Factory** resource for narrower scope).
2. **Access control (IAM)** → **Add** → **Add role assignment**.
3. Choose a role:

| Goal | Built-in role |
|------|----------------|
| Trigger and monitor pipelines ([BMC-documented fit](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Data_Integration_Connection_Profiles.htm)) | **Data Factory Contributor** |
| Run and monitor only; no ADF resource management | **Data Factory Operator** |
| Avoid unless required | **Contributor** / **Owner** on the resource group |

4. **Members:** **User, group, or service principal** → search the **app display name** (service principal).
5. **Review + assign**. Allow 1–5 minutes (sometimes longer) for propagation.

---

## Step 7 — Collect identifiers for Control-M

| Control-M field | Where to find it |
|-----------------|------------------|
| **Subscription ID** | **Subscriptions** → subscription GUID |
| **Resource Group Name** | ADF resource → resource group (exact name) |
| **Data Factory Name** | ADF resource name |
| **Pipeline Name** | ADF Studio → pipeline used for smoke test |
| **Parameters** | `{}` if the pipeline has no parameters |

Connection profile defaults (usually leave unchanged):

| Field | Default |
|-------|---------|
| **REST Login URL** | `login.microsoftonline.com` |
| **Management URL** | `management.azure.com` |

Sovereign clouds (GCC, China, etc.) use different endpoints—change only when your Azure administrator requires it.

### Connection profile example (Automation API)

```json
{
  "ADF_SERVPRINC": {
    "Type": "ConnectionProfile:ADF",
    "Identity Type": "PRINCIPAL",
    "Tenant ID": "<tenant-guid>",
    "Application ID": "<application-client-id>",
    "Client Secret": "<from-vault>",
    "Subscription ID": "<subscription-guid>",
    "Connection Timeout": "40",
    "HTTP Codes": "503",
    "Rerun Interval": "10",
    "Attempt Reruns": "3",
    "Centralized": true
  }
}
```

See [BMC ConnectionProfile:ADF](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/API_CodeRef_ConnectionProfiles_DataIntegration.htm).

### Job example (Automation API)

```json
{
  "Type": "Job:ADF",
  "ConnectionProfile": "ADF_SERVPRINC",
  "Resource Group Name": "<resource-group>",
  "Data Factory Name": "<factory-name>",
  "Pipeline Name": "<pipeline-name>",
  "Parameters": "{}",
  "Status Polling Frequency": "45",
  "Failure Tolerance": "3"
}
```

See [BMC Job:ADF](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/API_CodeRef_JobTypes_DataIntegration.htm).

---

## Step 8 — Validate Azure auth (before Control-M)

Use the repo script (reads credentials from environment variables only):

```bash
cd integrations/azure-data-factory
export TENANT_ID="<tenant-guid>"
export CLIENT_ID="<application-client-id>"
export CLIENT_SECRET="<secret-from-vault>"
# Optional — proves RBAC and pipeline names:
export AZURE_SUBSCRIPTION_ID="<subscription-guid>"
export ADF_RESOURCE_GROUP="<rg>"
export ADF_FACTORY_NAME="<factory>"
export ADF_PIPELINE_NAME="<pipeline>"
./scripts/validate-service-principal.sh
```

Manual token request (v2 endpoint):

```bash
curl -s -X POST "https://login.microsoftonline.com/${TENANT_ID}/oauth2/v2.0/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "client_id=${CLIENT_ID}" \
  -d "client_secret=${CLIENT_SECRET}" \
  -d "grant_type=client_credentials" \
  -d "scope=https://management.azure.com/.default"
```

Expect JSON containing `access_token`.

Optional pipeline trigger with Azure CLI:

```bash
az login --service-principal -u "$CLIENT_ID" -p "$CLIENT_SECRET" --tenant "$TENANT_ID"
az account set --subscription "$AZURE_SUBSCRIPTION_ID"
az datafactory pipeline create-run \
  --resource-group "$ADF_RESOURCE_GROUP" \
  --factory-name "$ADF_FACTORY_NAME" \
  --name "$ADF_PIPELINE_NAME"
```

Postman: import [integrations/azure-data-factory/postman](../integrations/azure-data-factory/postman/README.md) and set environment variables (no secrets in git).

---

## Step 9 — Control-M smoke test

1. Provision the ADF plugin on the Agent ([BMC](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Azure_Data_Factory.htm)):
   - Linux: `ctm provision image ADF_plugin.Linux`
   - Windows: `ctm provision image ADF_plugin.Windows`
2. **Configuration** → **Centralized Connection Profiles** → **Azure Data Factory**.
3. **Identity Type:** Service Principal. Enter Tenant ID, Application ID, Client Secret, Subscription ID.
4. **Test connection** against an Agent with the plugin installed.
5. Create one **Azure Data Factory** job: resource group, factory, pipeline, `{}` parameters. Submit and confirm **Ended OK** in Monitoring; confirm the run in ADF Studio.

---

## Secret rotation

1. Create a **new** client secret in the app registration.
2. Update the Control-M connection profile with the new secret (or vault reference if using external vault).
3. Test connection and run a short job.
4. Delete the old secret in Entra after cutover.

---

## Troubleshooting (Azure side)

| Symptom | Likely cause |
|---------|----------------|
| Token OK, ARM `403 AuthorizationFailed` | Missing RBAC, wrong scope, or wrong subscription ID |
| `7000215` / invalid client secret | Wrong value, expired secret, or copied Secret ID instead of Value |
| Consent / `65001` on token | Admin consent for Azure Service Management application permission |
| Pipeline not found | Mismatch in resource group, factory, or pipeline name |
| Works locally, fails from Agent | Firewall blocking `login.microsoftonline.com` or `management.azure.com` |
| Failed after rotation | Old secret still in connection profile |

**Conditional Access** policies that block service principal sign-in must be adjusted by Entra administrators.

---

## References

- [BMC — Azure Data Factory connection profile parameters](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Data_Integration_Connection_Profiles.htm)
- [BMC — Azure Data Factory job parameters](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Jobs_for_Data_Integration.htm)
- [BMC — Setting up Control-M for Azure Data Factory](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Azure_Data_Factory.htm)

---

## Operator checklist

Copy and track in your ticket or wiki (do not paste secrets):

- [ ] Application (client) ID and Directory (tenant) ID recorded
- [ ] Client secret created and stored in vault
- [ ] Service principal visible under Enterprise applications
- [ ] Data Factory Contributor or Operator assigned at RG or ADF scope
- [ ] Subscription ID, RG, factory, and pipeline names documented
- [ ] `validate-service-principal.sh` token step succeeds
- [ ] Optional: `az datafactory pipeline create-run` or Postman createRun succeeds
- [ ] Control-M connection profile test succeeds
- [ ] Control-M Job:ADF ends OK; run visible in ADF