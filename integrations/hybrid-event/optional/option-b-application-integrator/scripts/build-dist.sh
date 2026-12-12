#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI="$ROOT/application-integrator"
DIST="$ROOT/dist/IFCTMEVENT.0.1.00_stub"
rm -rf "$DIST"
mkdir -p "$DIST"
for f in CTMEVENT.ctmai \
  descriptor_CTMEVENT.Linux.json \
  descriptor_CTMEVENT.Windows.json \
  CTMEVENT_plugin.Linux.json \
  CTMEVENT_plugin.Windows.json; do
  test -f "$AI/$f" || { echo "Missing $AI/$f — run ./application-integrator/build-ctmai.sh first" >&2; exit 1; }
  cp "$AI/$f" "$DIST/"
done
cat > "$DIST/README.txt" <<'EOF'
Control-M Publish Event — Application Integrator STUB (Option B)

Not for production until Automation API path and auth are validated.
Option A (Dummy + eventsToAdd) is the recommended POC.

Rebuild: integrations/hybrid-event/BUILD.md
EOF
mkdir -p "$ROOT/dist"
(cd "$ROOT/dist" && zip -r -q IFCTMEVENT.0.1.00_stub.zip "$(basename "$DIST")")
echo "DIST=$DIST"
echo "ZIP=$ROOT/dist/IFCTMEVENT.0.1.00_stub.zip"