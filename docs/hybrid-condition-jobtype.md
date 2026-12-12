# Hybrid condition (event) publisher — job type concept

**Status:** Option A selected (Dec 2026)  
**Full architecture:** Project store `/cursor/stores/bc-4e35f957-01ad-47f5-84e7-6dd3d2e2e9d1/docs/hybrid-condition-jobtype.md`

## Decision: Option A

Neil chose **planning/marker job style** only: `Job:Dummy` (or any job) with **`eventsToAdd`** / **`eventsToWaitFor`**, plus EM **global event prefix** for SaaS ↔ self-hosted. **Application Integrator is not the primary path**; a stub remains under `integrations/hybrid-event/optional/`.

## Deliverable in this repo

- `integrations/hybrid-event/jobtype/publish-global-event/JOBTYPE.md`
- `integrations/hybrid-event/IMPORT.md`
- `integrations/hybrid-event/control-m/examples/hybrid-wave1-chain.json`
- `integrations/hybrid-event/control-m/examples/slack-migration-handoff-chain.json`
- `integrations/hybrid-event/docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`

## Hybrid chain (summary)

```
[SaaS]  PUBLISH_SAAS_DONE (Dummy)  →  out: HYBRID/SaaS_Wave1_Complete
         ↓ (global prefix replication)
[On-prem]  DOWNSTREAM_WORK  →  in: HYBRID/SaaS_Wave1_Complete
```