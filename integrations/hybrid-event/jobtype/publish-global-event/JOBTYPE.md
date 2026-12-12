# Job type: `publish-global-event` (Option A)

**Logical id:** `publish-global-event`  
**Control-M job type:** `Job:Dummy` (marker — no agent execution)  
**Decision:** Neil Option A — out-conditions only; no Application Integrator.

This is a **reusable folder/GitOps pattern**, not a registered EM job-type definition. Planners copy snippets from this directory into `_MigrationBridges` or application folders.

## When to use

- **Hybrid migration bridges** from [ctm-saas-migrator](https://github.com/neilcu/ctm-saas-migrator) (`hybrid-bridges/generate`, Slack `bridges` command).
- **Manual wave handoffs** (SaaS ↔ self-hosted) when a step should only **signal** completion via a **global** event.

Cross-server replication requires EM **Global Events Prefixes** (`GLOBAL_PREFIX` below). See [`../../docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`](../../docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md).

## Alignment with ctm-saas-migrator

| Migrator concept | integration-builder |
|------------------|---------------------|
| Folder `_MigrationBridges` | Same folder name in `slack-migration-handoff-chain.json` |
| Application `MigrationBridge` / SubApp `Bridges` | On bridge Dummy jobs |
| Gap `event` (e.g. `Warehouse-TO-Orders`) | `EVENT_NAME` variable; **wire** name `HYBRID/Warehouse-TO-Orders` |
| `bridge.integration.yaml` → `job_type` | Point to **`Job:Dummy`** and use this jobtype’s JSON fields (or a future named EM job type) |
| Roles `*_publisher` / `*_receiver` | `publisher-dummy.json` / `receiver-dummy.json` |

Migrator engine reference: `app/engine/bridge.py` (stub template uses `eventsToAdd` / `eventsToWaitFor` on publishers and receivers).

Slack migration flow: [`ctm-saas-migrator/slack_agent/README.md`](https://github.com/neilcu/ctm-saas-migrator/blob/main/slack_agent/README.md) — `conditions` → `bridges` / integration bridges.

Example bridge integration config: [`bridge.integration.example.yaml`](https://github.com/neilcu/ctm-saas-migrator/blob/main/bridge.integration.example.yaml).

## Dummy marker fields

| Field | Purpose |
|-------|---------|
| `Type` | `Job:Dummy` |
| `RunAs` | Dummy account on target server (e.g. `DUMMYUSR`) |
| `eventsToAdd` | On OK, add out-condition (`Type`: `AddEvents`) |
| `eventsToWaitFor` | (Receivers only) Wait before Dummy completes |
| `eventsToDelete` | (Optional on downstream workload jobs) Consume global event after run |
| `Variables` | Documentation / planning — **replace literals in `Event` before deploy** (API JSON does not auto-expand `%%` in this POC) |

### Planning variables (convention)

| Variable | Example | Meaning |
|----------|---------|---------|
| `GLOBAL_PREFIX` | `HYBRID` | EM global prefix row (From/To servers). Same as `hybrid-wave1-chain.json` and Project handoff. |
| `EVENT_NAME` | `Warehouse-TO-Orders` | Bare event name from migrator **hybrid gap** report (stable across servers). |
| `WIRE_EVENT` | `HYBRID/Warehouse-TO-Orders` | Value used in `eventsToAdd` / `eventsToWaitFor` / `eventsToDelete` |

**Rule:** `WIRE_EVENT` = `{GLOBAL_PREFIX}/{EVENT_NAME}` — keep `EVENT_NAME` identical to the migrator gap so on-prem and SaaS jobs stay aligned.

### Optional migrator integration parameters

When using `bridge_template=integration` in the migrator, generated jobs may carry variables matching [`bridge.integration.example.yaml`](https://github.com/neilcu/ctm-saas-migrator/blob/main/bridge.integration.example.yaml):

- `EventName`, `BridgeDirection`, `PeerConnectorLabel`, `PeerEnvironment`

Option A Dummy bridges **do not require** those variables to fire the condition; they are for labeling and future API bridges.

## Snippets in this folder

| File | Role |
|------|------|
| [`publisher-dummy.json`](publisher-dummy.json) | `*_Publisher` — adds global event on OK |
| [`receiver-dummy.json`](receiver-dummy.json) | `*_Receiver` — wait + re-add (migrator receiver pattern) |
| [`waiter-with-delete.json`](waiter-with-delete.json) | Real workload job: wait + optional delete |

Full examples:

- [`../../control-m/examples/hybrid-wave1-chain.json`](../../control-m/examples/hybrid-wave1-chain.json) — wave handoff POC  
- [`../../control-m/examples/slack-migration-handoff-chain.json`](../../control-m/examples/slack-migration-handoff-chain.json) — migrator bridge naming (`Warehouse-TO-Orders`, `Orders-Shipped`)

## Import order (Neil)

Handoff reference: Project store `internal/ctm-saas-migrator-hybrid-handoff.md`.

1. EM global prefix **`HYBRID`** (SaaS ↔ self-hosted both directions you need).  
2. Replace `@@SAAS_CTM_SERVER@@` / `@@ONPREM_CTM_SERVER@@` in JSON (or use `control-m/examples/lab-resolved/` for migrator lab examples `IN01` / `ctm-onprem-1`).  
3. Deploy **`slack-migration-handoff-chain.json`** (on-prem + SaaS folders) when migrator gaps need bridges; else prefer wave handoff only.  
4. Run **on-prem publishers** first for `needs_from_onprem` gaps; **SaaS publishers** for `needs_from_saas`.  
5. Lab validation: **`hybrid-wave1-chain.json`** — run `PUBLISH_SAAS_DONE` → verify `HYBRID/SaaS_Wave1_Complete` on on-prem → `DOWNSTREAM_WORK`.