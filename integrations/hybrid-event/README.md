# Hybrid event publisher (SaaS ↔ self-hosted)

Planners use these definitions to **publish a Control-M condition (event)** when a step completes, so a workflow can continue on another **Control-M/Server** under Unified View.

**This integration does not replace EM configuration.** Cross-server signaling requires a **Global Event Prefix** (Tools → Global Events Prefixes) that lists which **From** servers may publish and which **To** servers receive `PREFIX/condition-name`. The job definitions only name the event; replication is platform behavior.

Architecture background: Project store [`docs/hybrid-condition-jobtype.md`](https://github.com/neilcu/integration-builder/blob/main/docs/hybrid-condition-jobtype.md) (or coordinator copy under `/cursor/stores/.../docs/hybrid-condition-jobtype.md`).

## Prerequisites (EM / hybrid)

1. **Unified View** with SaaS and self-hosted servers connected.
2. **Global event prefix** (example `HYBRID`) configured **From** publisher server **To** waiter server(s), both directions if needed.
3. Jobs scheduled on the correct **ControlmServer** (see folder examples — replace `@@SAAS_CTM_SERVER@@` / `@@ONPREM_CTM_SERVER@@` before deploy).
4. Event names in jobs use the wire form `PREFIX/Suffix` (slash after prefix).

## Option A — Dummy marker + out-conditions (POC, default)

| When | Use |
|------|-----|
| You only need “add this named condition on OK” | **Option A** — no agent, no `.ctmai` |
| GitOps-friendly folder JSON | Import `control-m/examples/*.json` |

Publisher job: `Job:Dummy` (or any job) with `eventsToAdd` → `AddEvents` on successful end. Consumer job: `eventsToWaitFor` → `WaitForEvents` (optional `eventsToDelete` after run).

See [BUILD.md](BUILD.md) and `control-m/examples/`.

## Option B — Application Integrator (later)

| When | Use |
|------|-----|
| Dynamic event name from job vars, API **add/delete**, validation UX | **Option B** — `CTMEVENT.ctmai` stub under `application-integrator/` |
| Same EM token pattern as other AI integrations | Connection profile → Automation API |

Option B is a **stub** (template + build script); exact Automation API paths differ by SaaS vs on-prem EM version — confirm before production.

## Quick import

1. Edit server names and event suffixes in the example folders.
2. Deploy with **Control-M Automation API** `build` + `deploy` (or Planning import per your pipeline).
3. Order publisher folder on SaaS (or on-prem); verify waiter job runs after global replication.

## Open decisions (Neil)

| Topic | Options |
|-------|---------|
| Publish mechanism | **A** out-conditions only vs **B** API-driven add/delete |
| Naming | Catalog of suffixes vs free-text `%%EVENT_SUFFIX%%` variable |
| Option C | Call **event-handler-admin** service instead of raw EM API |
| Topology | One prefix per pair vs many From/To server pairs |