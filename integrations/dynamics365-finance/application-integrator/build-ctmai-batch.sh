#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$ROOT/../../.." && pwd)"
exec bash "$REPO/toolkit/build_ctmai.sh" \
  "$ROOT/D365BATCH.ctmai.template.json" \
  "$ROOT/D365BATCH.ctmai"