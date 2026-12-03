# Build MuleSoft Application Integrator package

Single **REST** job type: **Pattern A** POST + **Pattern B** poll in one `MULE.ctmai` (IFAAF + IFADF clones).

## Prerequisites

- IFA reference zips in `/cursor/stores/self/media/` (IFAAF, IFADF, IFDBX).
- Python 3.10+

## Regenerate

```bash
cd integrations/mulesoft/application-integrator
python3 regenerate-template-from-ifa.py
```

Outputs `MULE.ctmai.template.json` and `MULE.ctmai`.

## Import into Control-M (EM)

Do **not** use Planning **Import Jobtype** (that is for folder/job definitions). Install as an **Application Integrator plugin**:

1. Copy `MULE.ctmai` and **one** descriptor next to each other (same folder), e.g. `descriptor_MULE.Linux.json` for a Linux agent or `.Windows.json` for Windows.
2. In EM: Application Integrator → import using the **descriptor** (or `MULE_plugin.*.json`). Point at the folder; the descriptor lists `Installers: ["MULE.ctmai"]`.
3. EM **Application Integrator** must be at least **DRAIT.9.0.20.101** (see `PreReq.MinAI` in the descriptor).
4. Keep `MULE.ctmai` as the generated binary blob (starts with `H4sI…`). Do not open/re-save in a text editor.

## Dist bundle

```bash
cd integrations/mulesoft
./scripts/build-dist.sh
```

## Job parameters (placeholders until customer API)

| Parameter | Example |
|-----------|---------|
| `mule_base_url` | `https://customer-app.cloudhub.io` |
| `mule_trigger_path` | `/api/v1/runs` |
| `mule_status_path` | `/api/v1/runs` |
| `idempotency_token` | `Control-M-Idem_%%ORDERID` |
| `poll_attempts` | `60` |
| `poll_interval_sec` | `30` |

Tune JsonPath (`$.correlationId`, `$.status`) when OpenAPI is available.