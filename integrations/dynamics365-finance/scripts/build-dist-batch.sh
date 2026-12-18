#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI="$ROOT/application-integrator"
DIST="$ROOT/dist/IFD365BATCH.0.1.00"
rm -rf "$DIST"
mkdir -p "$DIST"

for f in D365BATCH.ctmai \
  descriptor_D365BATCH.Linux.json \
  descriptor_D365BATCH.Windows.json \
  D365BATCH_plugin.Linux.json \
  D365BATCH_plugin.Windows.json; do
  cp "$AI/$f" "$DIST/$f"
done

cat > "$DIST/README.txt" <<'EOF'
D365 Finance Batch Job — Control-M Application Integrator plugin

SetBatchJobToWaiting + GET BatchJobs poll for journal posting and other F&O batch jobs.
Install with Application Integrator >= DRAIT.9.0.20.101.

See docs/control-m-d365-finance-batch-odata.md
EOF

(cd "$ROOT/dist" && zip -r -q "IFD365BATCH.0.1.00.zip" "$(basename "$DIST")")
echo "ZIP=$ROOT/dist/IFD365BATCH.0.1.00.zip"