# Hybrid event publisher (SaaS ↔ self-hosted)

**Neil's default: Option A** — planning/marker jobs (`Job:Dummy`) with **out-conditions** (`eventsToAdd`) and **in-conditions** (`eventsToWaitFor`).

**Option B (alongside):** importable Application Integrator plugin (`application-integrator/CTMEVENT.ctmai`) for Automation API `run/event` add/delete when planners need a packaged AI job type.

Cross-server signaling uses Control-M **global events**: EM replicates `PREFIX/Suffix` when a **Global Event Prefix** is configured (Tools → Global Events Prefixes). This integration only names the event in folder JSON; it does not configure the prefix.

Architecture: Project store [`docs/hybrid-condition-jobtype.md`](https://github.com/neilcu/integration-builder/blob/cursor/hybrid-event-publisher-fab4/docs/hybrid-condition-jobtype.md) (canonical copy under `/cursor/stores/bc-4e35f957-01ad-47f5-84e7-6dd3d2e2e9d1/docs/hybrid-condition-jobtype.md`).

## What Neil should import first

1. Read [`docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`](docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md) and complete EM setup.
2. Follow [`IMPORT.md`](IMPORT.md).
3. Deploy **`control-m/examples/hybrid-wave1-chain.json`** — primary **SaaS → self-hosted** POC (publisher + waiter folders).

**Migrator / Slack alignment:** [`ctm-saas-migrator`](https://github.com/neilcu/ctm-saas-migrator) — [`slack_agent/README.md`](https://github.com/neilcu/ctm-saas-migrator/blob/main/slack_agent/README.md) (offline migration + `conditions` / `bridges`), [`bridge.integration.example.yaml`](https://github.com/neilcu/ctm-saas-migrator/blob/main/bridge.integration.example.yaml), engine [`app/engine/bridge.py`](https://github.com/neilcu/ctm-saas-migrator/blob/main/app/engine/bridge.py). Gap bridge JSON: **`control-m/examples/slack-migration-handoff-chain.json`**. Jobtype pattern: **`jobtype/publish-global-event/JOBTYPE.md`**.

Lab-only server names (`IN01`, `ctm-onprem-1`): see **`control-m/examples/lab-resolved/`** — committed templates keep `@@SAAS_CTM_SERVER@@` / `@@ONPREM_CTM_SERVER@@`.

Other examples: `dummy-publish-global-event.json` (single marker job), `reverse-onprem-publish.json` (on-prem → SaaS).

## Layout

| Path | Purpose |
|------|---------|
| `jobtype/publish-global-event/` | Named Option A pattern (`JOBTYPE.md` + copy-paste snippets) |
| `control-m/examples/` | Folder/job JSON (Automation API deploy format) |
| `control-m/examples/lab-resolved/` | Same chains with lab server names (examples only) |
| `docs/` | Checklist, Option A vs future Option B |
| `IMPORT.md` | Step-by-step deploy |
| `BUILD.md` | Placeholders and validation |
| `application-integrator/` | **Option B** — `CTMEVENT.ctmai`, build scripts, connection profile notes |
| `dist/` | `IFCTMEVENT.0.1.00.zip` install bundle |
| `postman/` | Postman v3 collection to test `run/event` before or alongside AI import |
| `optional/` | Archived early stub (superseded by `application-integrator/`) |

## Mechanism (Option A)

| Role | Job pattern |
|------|-------------|
| **Publisher** | `Job:Dummy` + `eventsToAdd` → `AddEvents` on OK → e.g. `HYBRID/SaaS_Wave1_Complete` |
| **Waiter** | Any job + `eventsToWaitFor` → `WaitForEvents`; optional `eventsToDelete` after run |

Replace `@@SAAS_CTM_SERVER@@` and `@@ONPREM_CTM_SERVER@@` with your Control-M/Server names before deploy.

## Still open (not blocking Option A)

- Event suffix naming catalog vs free text in Planning variables
- One global prefix row per server pair vs many
- Whether reverse chains need a second prefix direction (see checklist)