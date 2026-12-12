# Connection profile: EM Automation API

Use with job type `CTMEVENT12122026` (`Control-M Publish Global Event`).

## Endpoint

- **Base URL:** `https://<em-host>:8443` (no `/automation-api` suffix in `ctm_em_api_base`; paths are in the plugin).
- **Swagger (local):** `https://<em-host>:8443/automation-api`

## Connection profile fields (`con` group)

Configure on the **connection profile**, not on each job:

| Field | Purpose |
|-------|---------|
| `ctm_em_api_base` | `https://<em-host>:8443` or `:8446` (no `/automation-api` suffix) |
| `auth_mode` | `apikey` or `session` |
| `api_token` | BMC API token (`apikey` mode) |
| `api_user` / `api_password` | Session login (`session` mode) |
| `ConnectionTimeout` | REST timeout (IFA default) |

Jobs only select **Connection Profile:** (`CON_PRO`) plus the parameters below.

## Job parameters (`form` group)

| Parameter | Example | Notes |
|-----------|---------|--------|
| `global_prefix` | `HYBRID` | Must match EM **Global Events Prefix** row |
| `event_name` | `SaaS_Wave1_Complete` | Same bare name as Option A `EVENT_NAME` |
| `event_date` | `ODAT` | Automation API date token |
| `operation` | `add` / `delete` | `run/event` add or delete |
| `ctm_server` | SaaS Control-M/Server name | Hosting server for the event |

Wire condition: `{global_prefix}/{event_name}` (e.g. `HYBRID/SaaS_Wave1_Complete`).

## Hybrid pattern

1. Configure global prefix (see `docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`).
2. Run this AI job on the **publisher** server to call `run/event` add.
3. Optionally set **`eventsToAdd`** on the same job so Monitoring shows the out-condition without relying on API alone.
4. Deploy Option A chains from `control-m/examples/hybrid-wave1-chain.json` for planners who do not use Application Integrator.