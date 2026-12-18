#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:$PYTHONPATH}"

usage() {
  echo "Usage: $0 <batch-ok|batch-fail> [batch_job_id]"
  exit 2
}

[[ $# -ge 1 ]] || usage
SCENARIO="$1"
BATCH_ID="${2:-5637144576}"
case "$SCENARIO" in
  batch-ok|batch-fail) ;;
  *) usage ;;
esac

python3 -m d365dmf_ctm batch --scenario "$SCENARIO" --batch-job-id "$BATCH_ID"