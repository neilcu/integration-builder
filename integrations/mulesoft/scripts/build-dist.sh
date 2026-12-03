#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI="$ROOT/application-integrator"
DIST="$ROOT/dist/IFMULE.0.1.00_placeholder"
rm -rf "$DIST"
mkdir -p "$DIST"
cp "$AI/MULE.ctmai" "$AI"/descriptor_MULE.*.json "$AI"/MULE_plugin.*.json "$DIST/"
echo "Built $DIST"
