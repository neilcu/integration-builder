# Global event prefix checklist (EM)

Required for **cross-server** conditions (SaaS ↔ self-hosted). Option A jobs only **name** the event; EM **replicates** it when this prefix exists.

## Before importing folder JSON

- [ ] **Unified View** includes SaaS and self-hosted Control-M/Servers you will use.
- [ ] **Tools → Global Events Prefixes** (or equivalent in your EM version) is available to your role.
- [ ] Prefix name chosen (example: `HYBRID`) — wire event = `HYBRID/<suffix>` (slash separates prefix from suffix).
- [ ] **From** server(s): publisher folder’s `ControlmServer` (e.g. SaaS) listed as allowed to publish under this prefix.
- [ ] **To** server(s): waiter folder’s `ControlmServer` (e.g. on-prem) listed as receiver for this prefix.
- [ ] **Reverse flow** (optional): if using `reverse-onprem-publish.json`, add a prefix row or direction allowing on-prem **From** → SaaS **To**.
- [ ] Test event suffix documented (example: `SaaS_Wave1_Complete` → full name `HYBRID/SaaS_Wave1_Complete`).
- [ ] Planning: jobs bound to correct **ControlmServer** (matches prefix From/To).

## After deploy

- [ ] Publisher Dummy job completes OK.
- [ ] Condition visible on target server (Monitoring / events).
- [ ] Waiter job leaves Wait state and runs when condition is present.
- [ ] Optional: waiter **Delete Events** clears condition after success (avoids duplicate triggers).

## References

- BMC SaaS: [Events](https://documents.bmc.com/supportu/controlm-saas/en-US/Documentation/Events.htm) (global events)
- BMC 9.0.x: [Global Conditions Prefixes](https://documents.bmc.com/supportu/ctrlm9/help/Main_help/en-US/Tools_Global_Conditions.htm)