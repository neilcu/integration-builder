#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
exec bash "$ROOT/toolkit/build_ctmai.sh" "$HERE/MULE.ctmai.template.json" "$HERE/MULE.ctmai"
