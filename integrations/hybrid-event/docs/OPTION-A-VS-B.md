# Option A vs Option B

| | **Option A — planning JSON** | **Option B — Application Integrator** |
|---|------------------------------|----------------------------------------|
| **Status** | Neil's **default** POC path | **Available** for API-driven publish |
| **Job type** | `Job:Dummy` + `eventsToAdd` / `eventsToWaitFor` | `Job:ApplicationIntegrator:CTMEVENT12122026` |
| **Agent / EM plugin** | None | `CTMEVENT.ctmai` + descriptors (`dist/IFCTMEVENT.0.1.00.zip`) |
| **Cross-server** | EM global event prefix replicates `PREFIX/Suffix` | Same prefix requirement |
| **GitOps** | `control-m/examples/*.json` | Same folder + `application-integrator-publish-global-event.json` |
| **Publish mechanism** | Job ends OK → Control-M adds out-condition | `POST /automation-api/run/event/{server}` (+ optional `eventsToAdd` on job) |

## When to use Option B

- Connection-profile auth to EM Automation API (API token or session login).
- Packaged job type for planners who should not hand-edit `eventsToAdd`.
- Runtime **delete** via Automation API (`operation=delete`).

## When to stay on Option A

- No Application Integrator install or EM API access.
- Hybrid migrator bridges and Slack handoff chains (Dummy markers only).

## Build

- Option A: no build — see `BUILD.md` placeholders.
- Option B: `application-integrator/regenerate-template-from-ifa.py` → `scripts/build-dist.sh`.

## Option C (out of repo)

Centralized naming/audit via `event-handler-admin` — not scaffolded here.