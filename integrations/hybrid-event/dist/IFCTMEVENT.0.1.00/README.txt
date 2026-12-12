Control-M Publish Global Event — Application Integrator (Option B)

Install on EM with Application Integrator >= DRAIT.9.0.20.101.
Import descriptor_CTMEVENT.Linux.json (or Windows) and CTMEVENT.ctmai.

Connection profile: ctm_em_api_base (https://host:8443, no path), auth_mode session|apikey,
api_user/api_password or api_token (x-api-key). Job params: GLOBAL_PREFIX, EVENT_NAME,
EVENT_DATE, OPERATION (add|delete), CTM_SERVER.

Pair with EM Global Events Prefix (e.g. HYBRID) and Option A examples:
  control-m/examples/hybrid-wave1-chain.json
  control-m/examples/slack-migration-handoff-chain.json

Rebuild: integrations/hybrid-event/BUILD.md
