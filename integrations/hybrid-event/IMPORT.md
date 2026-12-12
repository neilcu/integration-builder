# Import instructions

## Option A (recommended default)

Neil's primary path: **Dummy/marker jobs** with `eventsToAdd` / `eventsToWaitFor`. No Application Integrator.

1. Complete [`docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`](docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md).
2. Edit `control-m/examples/hybrid-wave1-chain.json` (replace `@@SAAS_CTM_SERVER@@`, `@@ONPREM_CTM_SERVER@@`).
3. `ctm build` + `ctm deploy` (or Planning import).

See **§4** below for migrator bridge chains.

## Option B (Application Integrator)

Use when planners need **Automation API** `run/event` add/delete with a connection profile (alongside Option A JSON).

### 1. EM prerequisites

Same global prefix checklist as Option A.

### 2. Install AI plugin

1. On the EM Application Integrator host, unzip `dist/IFCTMEVENT.0.1.00.zip`.
2. Import `descriptor_CTMEVENT.Linux.json` (or Windows) and `CTMEVENT.ctmai` per your EM procedures.
3. Rebuild locally if needed: [`BUILD.md`](BUILD.md).

Job type id: **`CTMEVENT12122026`** — display name **Control-M Publish Global Event**.

### 3. Connection profile

See [`application-integrator/connection-profile-em-automation-api.notes.md`](application-integrator/connection-profile-em-automation-api.notes.md).

- Connection profile (not job): `ctm_em_api_base`, `auth_mode`, `api_token` and/or `api_user`/`api_password`
- Jobs: pick profile via `CON_PRO` / `ConnectionProfile` and set event fields only

### 4. Example job JSON

`control-m/examples/application-integrator-publish-global-event.json` — mirrors `hybrid-wave1-chain.json` publisher with:

- REST add via Automation API (`operation=add`)
- Optional **`eventsToAdd`** on the same job for a visible out-condition in Monitoring

Align **`event_name`** / prefix with:

- `control-m/examples/hybrid-wave1-chain.json`
- `control-m/examples/slack-migration-handoff-chain.json`

### 5. Test order

1. **Optional API smoke test:** Postman collection in [`postman/`](postman/README.md) (same URLs as the plugin; lab base URL `https://134.119.182.134:8446/automation-api`).
2. Run AI publisher on SaaS server → job ends OK.
3. Confirm condition on on-prem (global prefix replication).
4. Run downstream waiter from Option A chain or custom job.

## Migrator bridge handoff (Option A and B)

When [ctm-saas-migrator](https://github.com/neilcu/ctm-saas-migrator) reports hybrid gaps:

1. Keep **`HYBRID`** prefix and gap **`EVENT_NAME`** values.
2. Deploy **`slack-migration-handoff-chain.json`**.
3. Use **`jobtype/publish-global-event/`** snippets for extra gaps.

## Example index

| File | Use |
|------|-----|
| `hybrid-wave1-chain.json` | Option A wave POC |
| `slack-migration-handoff-chain.json` | Migrator bridges |
| `application-integrator-publish-global-event.json` | Option B API publisher |
| `dummy-publish-global-event.json` | Single Option A snippet |
| `scenarios-manifest.json` | Index |