# Option B — Application Integrator (future / not required)

> **Not required for hybrid event POC.** Neil chose **Option A** (planning JSON + out-conditions). Keep this tree for a possible later phase only.

Stub job type `CTMEVENT12122026` — placeholder Automation API POST. Validate EM/SaaS API paths before any EM import.

```bash
cd integrations/hybrid-event/optional/option-b-application-integrator/application-integrator
./build-ctmai.sh
cd ..
./scripts/build-dist.sh
```

Example job JSON: `examples/application-integrator-publish-event.json`