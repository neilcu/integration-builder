# Hybrid condition (event) publisher — job type concept

**Status:** Option A selected (Dec 2026)  
**Full architecture:** Project store `/cursor/stores/bc-4e35f957-01ad-47f5-84e7-6dd3d2e2e9d1/docs/hybrid-condition-jobtype.md`

## Decision: Option A

Neil's **default** is **planning/marker job style**: `Job:Dummy` with **`eventsToAdd`** / **`eventsToWaitFor`**, plus EM **global event prefix** for SaaS ↔ self-hosted. **Application Integrator (Option B)** is available under `integrations/hybrid-event/application-integrator/` for Automation API publish when needed.

## Deliverable in this repo

- `integrations/hybrid-event/jobtype/publish-global-event/JOBTYPE.md`
- `integrations/hybrid-event/IMPORT.md`
- `integrations/hybrid-event/control-m/examples/hybrid-wave1-chain.json`
- `integrations/hybrid-event/control-m/examples/slack-migration-handoff-chain.json`
- `integrations/hybrid-event/docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`
- `integrations/hybrid-event/application-integrator/` (Option B `.ctmai`)
- `integrations/hybrid-event/dist/IFCTMEVENT.0.1.00.zip`

## Hybrid chain (summary)

```
[SaaS]  PUBLISH_SAAS_DONE (Dummy)  →  out: HYBRID/SaaS_Wave1_Complete
         ↓ (global prefix replication)
[On-prem]  DOWNSTREAM_WORK  →  in: HYBRID/SaaS_Wave1_Complete
```