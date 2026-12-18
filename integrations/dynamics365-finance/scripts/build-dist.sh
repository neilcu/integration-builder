#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI="$ROOT/application-integrator"
DIST="$ROOT/dist/IFD365DMF.0.1.00"
rm -rf "$DIST"
mkdir -p "$DIST"

for f in D365DMF.ctmai \
  descriptor_D365DMF.Linux.json \
  descriptor_D365DMF.Windows.json \
  D365DMF_plugin.Linux.json \
  D365DMF_plugin.Windows.json; do
  cp "$AI/$f" "$DIST/$f"
done

cat > "$DIST/README.txt" <<'EOF'
D365 Finance DMF Package — Control-M Application Integrator plugin

Install on EM with Application Integrator >= DRAIT.9.0.20.101.
Import descriptor_D365DMF.Linux.json (or Windows) and D365DMF.ctmai.

Job type D365DMF: Import/Export package APIs + GetExecutionSummaryStatus poll.
For F&O batch jobs (journal posting), import IFD365BATCH.0.1.00.zip instead.

Rebuild from repo: see integrations/dynamics365-finance/BUILD.md
EOF

(cd "$ROOT/dist" && zip -r -q "IFD365DMF.0.1.00.zip" "$(basename "$DIST")")
echo "DIST=$DIST"
echo "ZIP=$ROOT/dist/IFD365DMF.0.1.00.zip"
ls -la "$DIST" "$ROOT/dist/IFD365DMF.0.1.00.zip"