# Import instructions (Option A)

## 1. EM prerequisites

Complete [`docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`](docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md) before deploying jobs.

## 2. Prepare JSON

Open `control-m/examples/hybrid-wave1-chain.json` and replace:

- `@@SAAS_CTM_SERVER@@` → your SaaS Control-M/Server name (publisher folder)
- `@@ONPREM_CTM_SERVER@@` → your self-hosted Control-M/Server name (waiter folder)

Confirm event names match your prefix (default example: `HYBRID/SaaS_Wave1_Complete`). Optional lab copy: `control-m/examples/lab-resolved/hybrid-wave1-chain.json` (`IN01` / `ctm-onprem-1` — verify in EM).

## 3. Deploy

**Automation API (typical):**

1. `ctm build` the JSON file to produce a deployable payload.
2. `ctm deploy` to your target Control-M environment.

**Planning UI (alternative):**

1. Create folders `HYBRID_Wave1_SaaS` and `HYBRID_Wave1_OnPrem` on the correct servers.
2. Add jobs matching the example: Dummy publisher with **Add Events** on OK; downstream job with **Wait for Events** (+ optional **Delete Events**).

Exported JSON from a working manual folder can replace the example for GitOps.

## 4. Test order

1. Run `HYBRID_Wave1_SaaS` / `PUBLISH_SAAS_DONE` (Dummy → should end OK immediately).
2. Verify global condition on the on-prem server.
3. Run or order `HYBRID_Wave1_OnPrem` / `DOWNSTREAM_WORK`.

## 5. Migrator bridge handoff (when gaps remain)

When [ctm-saas-migrator](https://github.com/neilcu/ctm-saas-migrator) reports hybrid gaps (`conditions` in Slack):

1. Prefer **global prefix `HYBRID`** and keep **gap event names** (e.g. `Warehouse-TO-Orders`) in `EVENT_NAME`; wire as `HYBRID/Warehouse-TO-Orders`.
2. Edit and deploy **`slack-migration-handoff-chain.json`** — deploy `_MigrationBridges_OnPrem` to self-hosted and `_MigrationBridges_SaaS` to SaaS.
3. Copy snippets from **`jobtype/publish-global-event/`** for additional gaps.

## 6. Other examples

| File | Use |
|------|-----|
| `slack-migration-handoff-chain.json` | Migrator-aligned `_MigrationBridges_*` Dummy bridges |
| `dummy-publish-global-event.json` | Single publisher job snippet |
| `reverse-onprem-publish.json` | On-prem publishes, SaaS waits (needs reverse prefix direction) |
| `scenarios-manifest.json` | Index of examples |

## Not in scope

Do **not** import `optional/option-b-application-integrator/` for this POC unless requirements change to API-driven publish.