# Hybrid event — Postman (Automation API)

Git-native **Postman v3** collection and environment for the same REST calls as Application Integrator job type **CTMEVENT12122026** (`application-integrator/build_ctmevent_template_from_ifa.py`).

## Import

1. In Postman, use **Import** and select this folder or the files under `postman/collections/hybrid-event-ctmevent/` and `postman/environments/Hybrid Event EM Automation API.environment.yaml`.
2. Activate the **Hybrid Event EM Automation API** environment.

## Credentials

| Variable | Purpose |
|----------|---------|
| `automation_api_base` | Lab default `https://134.119.182.134:8446/automation-api` |
| `api_token` | Paste a BMC API token here, **or** run **Session login** to populate it from the JSON `token` field |
| `ctm_api_token` | Optional alias; add/delete requests copy it to `api_token` when `api_token` is empty |

**API key only:** set `api_token` (or `ctm_api_token`), set collection variables `ctm_server`, `event_name`, etc., then run **Add global event**.

**Session login:** set environment `api_user` / `api_password` (or edit the login body), run **Control-M session login**, then **Add global event**. Requests send both `Authorization: Bearer {{api_token}}` and `x-api-key: {{api_token}}` like the plugin.

## Collection variables

Set **global_prefix** (default `HYBRID`), **event_name**, **event_date** (`ODAT`), and **ctm_server** (publisher Control-M/Server name) before add/delete.

## Verify with Option A

After a successful **Add global event**:

1. Ensure EM **global event prefix** matches `global_prefix` (see `docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`).
2. Deploy or run the Option A waiter chain from `control-m/examples/hybrid-wave1-chain.json` on the receiving server — the receiver Dummy waits for `HYBRID/{event_name}` (or your prefix/name).
3. When the global condition appears and the waiter completes, the API publish path is validated alongside native `eventsToWaitFor` planning.

To clean up, run **Delete global event** with the same `ctm_server`, prefix, name, and date.

## Layout

- `postman/collections/hybrid-event-ctmevent/` — session login, add, delete requests
- `postman/environments/Hybrid Event EM Automation API.environment.yaml` — base URL and secrets

Connection profile notes: `../application-integrator/connection-profile-em-automation-api.notes.md`.