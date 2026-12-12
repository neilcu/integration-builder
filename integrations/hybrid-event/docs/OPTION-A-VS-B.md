# Option A build style (decision)

**Neil (Dec 2026): Option A only** for hybrid condition publishing.

| | **Option A — deliverable** | **Option B — future only** |
|---|---------------------------|----------------------------|
| **Status** | **Ship this** | Archived under `optional/option-b-application-integrator/` |
| **Job type** | `Job:Dummy` (marker) + `eventsToAdd` / `eventsToWaitFor` | Application Integrator `CTMEVENT` REST stub |
| **Agent / EM plugin** | None | `.ctmai` + descriptors (not imported for POC) |
| **Cross-server** | EM global event prefix replicates `PREFIX/Suffix` | Same; API add would not remove prefix requirement |
| **GitOps** | `control-m/examples/*.json` | Not part of Neil's path |

## When Option B might return

Only if planners later need Automation API **add/delete** at runtime, connection-profile auth to EM, or a packaged AI job type instead of editing `eventsToAdd` in JSON/Planning.

Until then: use **IMPORT.md**, **GLOBAL-EVENT-PREFIX-CHECKLIST.md**, and **hybrid-wave1-chain.json**.

## Option C (out of repo)

Centralized naming/audit via `event-handler-admin` — not scaffolded here; revisit if Neil wants a service boundary instead of raw conditions.