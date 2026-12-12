# Option A vs Option B — hybrid event publisher

| | **Option A** (this POC) | **Option B** (stub in repo) |
|---|------------------------|----------------------------|
| **Job type** | `Job:Dummy` or any job + `eventsToAdd` | Application Integrator `CTMEVENT` REST job |
| **Agent** | None (dummy) | AI runtime on agent / connection profile |
| **Cross-server** | EM **global event prefix** replicates out-condition | Same — API add still creates a condition EM must replicate if global name used |
| **Dynamic names** | Variables in Planning; literal in JSON until deploy descriptor | Job params → REST body `{{global_prefix}}/{{event_suffix}}` |
| **Delete on failure** | On-Do / `eventsToDelete` on other jobs | Optional API `delete` op in plugin (not implemented in stub) |
| **GitOps** | Folder JSON in `control-m/examples/` | `.ctmai` + descriptors + optional dist zip |

## Recommendation

1. **POC with Option A** after Neil confirms global prefix `HYBRID` (or chosen name) in EM.
2. Adopt **Option B** only if planners need Automation API add/delete, connection-profile auth, or a packaged job type without hand-editing `eventsToAdd`.
3. **Option C** (call `event-handler-admin`) if naming policy and audit should centralize outside EM.

## Option B stub scope

The template posts a **placeholder** Automation API payload. Neil must align:

- API base URL (SaaS gateway vs on-prem EM)
- Path (`/automation-api/.../session/event` or version-specific)
- Auth (API token header vs OAuth)

Do not import the stub `.ctmai` until paths are validated in Neil's environment.