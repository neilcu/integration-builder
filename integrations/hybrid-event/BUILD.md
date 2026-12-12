# Build: hybrid event publisher

No compile step for **Option A**. Optional **Option B** encodes an Application Integrator plugin.

## Option A — folder / job JSON (POC)

Artifacts live in `control-m/examples/`. They are **Automation API–style** definitions (nested folder objects, `eventsToAdd` / `eventsToWaitFor`).

### Before deploy

1. Replace placeholders:
   - `@@SAAS_CTM_SERVER@@` — Control-M/Server that publishes the global out-condition
   - `@@ONPREM_CTM_SERVER@@` — server that waits on the condition
   - `HYBRID` — your **global event prefix** (must match EM prefix configuration)
   - `SaaS_Wave1_Complete` — condition suffix (wire name = `HYBRID/SaaS_Wave1_Complete`)
2. Confirm global prefix **From → To** in EM for that event name.
3. Deploy (example):

```bash
# Illustrative — use your CI token, host, and descriptor pipeline
# ctm build hybrid-wave1-chain.json > build.json
# ctm deploy build.json
```

### Validate (conceptual)

1. Run publisher dummy on source server → job ends OK.
2. Confirm condition `HYBRID/SaaS_Wave1_Complete` exists on target server (Monitoring / events).
3. Downstream job runs when in-condition is satisfied.

### Single-job template

`control-m/examples/dummy-publish-global-event.json` — copy into any folder as a reusable publisher stub.

## Option B — Application Integrator stub

```bash
cd integrations/hybrid-event/application-integrator
./build-ctmai.sh
```

Produces `CTMEVENT.ctmai` from `CTMEVENT.ctmai.template.json` (uses repo-root `toolkit/build_ctmai.sh`).

Import on EM: descriptor `descriptor_CTMEVENT.Linux.json` + `CTMEVENT.ctmai` (MinAI **DRAIT.9.0.20.101**).

**When Option B is needed (not Option A):**

- Add/delete events via API at runtime (not only job out-conditions on OK).
- Enforce parameters in a dedicated job type form (`event_suffix`, `global_prefix`, `operation`).
- Integrate with OAuth/token connection profile to EM Automation API gateway.

**When Option A is enough:**

- Static or variable-driven **out-conditions** on a Dummy/marker job are sufficient and hybrid prefix is configured.

## Dist bundle (Option B only)

```bash
cd integrations/hybrid-event
./scripts/build-dist.sh
```

Optional; copies `CTMEVENT.ctmai` + descriptors into `dist/IFCTMEVENT.0.1.00_stub/`.