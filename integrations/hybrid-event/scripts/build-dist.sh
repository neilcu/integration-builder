#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI="$ROOT/application-integrator"
DIST="$ROOT/dist/IFCTMEVENT.0.1.00"
rm -rf "$DIST"
mkdir -p "$DIST"

for f in CTMEVENT.ctmai \
  descriptor_CTMEVENT.Linux.json \
  descriptor_CTMEVENT.Windows.json \
  CTMEVENT_plugin.Linux.json \
  CTMEVENT_plugin.Windows.json; do
  test -f "$AI/$f" || {
    echo "Missing $AI/$f — run ./application-integrator/regenerate-template-from-ifa.py first" >&2
    exit 1
  }
  cp "$AI/$f" "$DIST/"
done

cat > "$DIST/README.txt" <<'EOF'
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
EOF

mkdir -p "$ROOT/dist"
(cd "$ROOT/dist" && zip -r -q IFCTMEVENT.0.1.00.zip "$(basename "$DIST")")
echo "DIST=$DIST"
echo "ZIP=$ROOT/dist/IFCTMEVENT.0.1.00.zip"
ls -la "$DIST/CTMEVENT.ctmai" "$ROOT/dist/IFCTMEVENT.0.1.00.zip"