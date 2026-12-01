# Control-M Application Integrator integration factory

Reusable patterns for building **REST Application Integrator** job types (`.ctmai` + descriptors). Reference BMC packages (**IFAAF**, **IFADF**, **IFAHD**, **IFDBX**) supply **structure only** — decoded in the Project store, not committed here. See [references/README.md](../references/README.md).

## Repository layout

| Path | Role |
|------|------|
| `integrations/<product>/` | One customer/product plugin + optional dev client |
| `toolkit/` | IFA zip decode, `build_ctmai.sh`, generic dist helper |
| `docs/` | Cross-integration architecture (this file) |
| `references/` | Pointers to external IFA zips and non-vendored baselines |

**Integrations:**

- [`integrations/sapiens/`](../integrations/sapiens/README.md) — Sapiens ACE (Application Integrator + mock CLI)
- [`integrations/mulesoft/`](../integrations/mulesoft/README.md) — MuleSoft (**Web Services REST/SOAP** first)

## IFA reference matrix (patterns only)

| Package | Product | Ops metaphor | Typical reuse |
|---------|---------|--------------|---------------|
| **IFAAF** | Airflow | `POST` submit → `GET` poll | Long-running batch with status field |
| **IFADF** | Azure Data Factory | OAuth pre-exec, reruns | Token + `RerunStepPairs` |
| **IFAHD** | HDInsight | Basic auth REST | Thin submit/poll when no OAuth |
| **IFDBX** | Databricks | OAuth OIDC, idempotency | `Control-M-Idem_%%ORDERID`, dual `restURLs` |

**Mechanism:** `executionTypes[].ops[]` phases (`pre-execute`, `execute`, `post-execute`) with REST `cmds[]`, `extractInfo` / JSONPath → runtime output variables, `handleRc`, retries.

## Agent shell vs Application Integrator vs Web Services

| Concern | Agent command job | Application Integrator | Web Services REST/SOAP |
|---------|-------------------|------------------------|------------------------|
| Submit | Shell / script | REST op in `.ctmai` | One HTTP/SOAP call per job |
| Status | Script exit | Poll in `.ctmai` | Second job + OutputHandling |
| Auth | Local secrets | Profile + OAuth pre-op | Web Services connection profile |
| Best for | MF CLI dev | Sapiens-style APIs | **MuleSoft, generic HTTP** |

## Build pipeline (Application Integrator products)

1. Template from IFA JSON (`toolkit/ifa_decode.py`)
2. Encode (`toolkit/build_ctmai.sh`)
3. Bundle dist/
4. Smoke scripts

MuleSoft v1 uses JSON job examples only (no `.ctmai`).

## Related

- MuleSoft discovery: [integrations/mulesoft/docs/USE-CASE-DISCOVERY.md](../integrations/mulesoft/docs/USE-CASE-DISCOVERY.md)
- Sapiens: [integrations/sapiens/README.md](../integrations/sapiens/README.md)
