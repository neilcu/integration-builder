# Build: hybrid event publisher (Option A)

There is **no build step**. Deliverables are JSON folder definitions under `control-m/examples/`.

**Neil's decision:** Option A only. Application Integrator artifacts live under `optional/option-b-application-integrator/` for a possible future phase — **do not import** for this POC.

## Placeholders (edit before deploy)

| Token | Set to |
|-------|--------|
| `@@SAAS_CTM_SERVER@@` | Control-M/Server that **publishes** the global out-condition |
| `@@ONPREM_CTM_SERVER@@` | Control-M/Server that **waits** on the condition |
| `HYBRID` | Your EM **global event prefix** (wire name = `HYBRID/<suffix>`) |
| `SaaS_Wave1_Complete` | Condition suffix (example) |

## Primary chain (SaaS → self-hosted)

File: `control-m/examples/hybrid-wave1-chain.json`

| Object | Job | Event |
|--------|-----|-------|
| `HYBRID_Wave1_SaaS.PUBLISH_SAAS_DONE` | Dummy publisher | Adds `HYBRID/SaaS_Wave1_Complete` |
| `HYBRID_Wave1_OnPrem.DOWNSTREAM_WORK` | Command waiter | Waits on same event; deletes after OK |

## Deploy (Automation API)

Use your standard pipeline (host, token, environment). Illustrative:

```bash
# After editing placeholders in hybrid-wave1-chain.json
ctm build hybrid-wave1-chain.json -o hybrid-wave1-built.json
ctm deploy hybrid-wave1-built.json
```

Or import through Planning / GitOps tooling that accepts the same JSON shape.

## Validate

1. Prefix checklist complete (`docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`).
2. Order/run publisher on SaaS server → job ends OK.
3. In Monitoring, confirm condition exists on self-hosted server (may show as `HYBRID/SaaS_Wave1_Complete`).
4. Downstream job runs when in-condition is satisfied.

## Copy-paste template

`control-m/examples/dummy-publish-global-event.json` — one Dummy job with `eventsToAdd`; drop into any folder definition.

## Optional future path

See `optional/README.md` (Option B Application Integrator stub — not part of Neil's deliverable).