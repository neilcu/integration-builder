#!/bin/bash
# Run a named DMF mock scenario (import/export ok/fail).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:$PYTHONPATH}"

usage() {
  cat <<EOF
Usage: $0 <scenario>

Scenarios:
  import-ok     Import path succeeds (DMF Succeeded)
  export-ok     Export path succeeds
  import-fail   Import ends Failed
  export-fail   Export ends Failed

Environment:
  D365DMF_USE_MOCK=1 (default) uses in-process mock.
EOF
  exit 2
}

[[ $# -eq 1 ]] || usage
SCENARIO="$1"
case "$SCENARIO" in
  import-ok|export-ok|import-fail|export-fail) ;;
  *) usage ;;
esac

echo "=== DMF scenario=$SCENARIO ==="
set +e
OUTPUT=$(python3 -m d365dmf_ctm run --scenario "$SCENARIO" 2>&1)
RC=$?
set -e
echo "$OUTPUT"
echo "=== d365dmf run exit RC=$RC ==="
exit "$RC"