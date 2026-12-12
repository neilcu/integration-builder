# Connection profile: EM Automation API

Use with job type `CTMEVENT12122026` (`Control-M Publish Global Event`).

## Endpoint

- **Base URL:** `https://<em-host>:8443` (no `/automation-api` suffix in `ctm_em_api_base`; paths are in the plugin).
- **Swagger (local):** `https://<em-host>:8443/automation-api`

## Authentication

| `auth_mode` | Setup |
|-------------|--------|
| `apikey` | Set `api_token` to a BMC API token (`x-api-key` header). Skip session login pre-step. |
| `session` | Set `api_user` / `api_password`; pre-execute calls `POST /automation-api/session/login` and stores the token in encrypted `api_token` for Bearer + `x-api-key`. |

## Job parameters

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