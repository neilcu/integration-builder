#!/usr/bin/env bash
# Validate Entra client-credentials token for D365 F&O (Control-M D365DMF plugin).
# Required: TENANT_ID, CLIENT_ID, CLIENT_SECRET, D365_ENVIRONMENT_URL
# Optional DMF smoke:
#   DMF_EXECUTION_ID — poll GetExecutionSummaryStatus only
#   or submit import: DMF_DEFINITION_GROUP_ID, LEGAL_ENTITY_ID, DMF_PACKAGE_URL
#   or submit export: DMF_DEFINITION_GROUP_ID, LEGAL_ENTITY_ID, DMF_PACKAGE_NAME
set -euo pipefail

require_var() {
  local name="$1"
  if [[ -z "${!name:-}" ]]; then
    echo "ERROR: ${name} is not set." >&2
    exit 1
  fi
}

require_var TENANT_ID
require_var CLIENT_ID
require_var CLIENT_SECRET
require_var D365_ENVIRONMENT_URL

ENV_URL="${D365_ENVIRONMENT_URL%/}"
SCOPE_ENC="$(python3 -c "import urllib.parse; print(urllib.parse.quote('${ENV_URL}/.default', safe=''))")"

echo "==> Requesting access token (scope: ${ENV_URL}/.default)"
response="$(
  curl -sS -X POST "https://login.microsoftonline.com/${TENANT_ID}/oauth2/v2.0/token" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "client_id=${CLIENT_ID}" \
    -d "client_secret=${CLIENT_SECRET}" \
    -d "grant_type=client_credentials" \
    -d "scope=${SCOPE_ENC}"
)"

if echo "$response" | grep -q '"error"'; then
  echo "Token request failed:"
  echo "$response" | sed 's/"access_token":"[^"]*"/"access_token":"<redacted>"/g'
  exit 1
fi

if ! echo "$response" | grep -q '"access_token"'; then
  echo "Unexpected token response (no access_token):"
  echo "$response"
  exit 1
fi

ACCESS_TOKEN="$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")"
echo "OK: access_token received."

echo "==> OData metadata HEAD check"
meta_code="$(curl -sS -o /dev/null -w '%{http_code}' \
  -H "Authorization: Bearer ${ACCESS_TOKEN}" \
  "${ENV_URL}/data/\$metadata")"
if [[ "$meta_code" != "200" ]]; then
  echo "WARN: GET /data/\$metadata returned HTTP ${meta_code} (check F&O Entra app registration and service user)."
else
  echo "OK: /data/\$metadata HTTP 200."
fi

dmf_post() {
  local action="$1"
  local body="$2"
  curl -sS -X POST \
    -H "Authorization: Bearer ${ACCESS_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "$body" \
    "${ENV_URL}/data/DataManagementDefinitionGroups/Microsoft.Dynamics.DataEntities.${action}"
}

if [[ -n "${DMF_EXECUTION_ID:-}" ]]; then
  echo "==> GetExecutionSummaryStatus (executionId=${DMF_EXECUTION_ID})"
  status_json="$(dmf_post GetExecutionSummaryStatus "{\"executionId\":\"${DMF_EXECUTION_ID}\"}")"
  echo "$status_json"
  exit 0
fi

if [[ -n "${DMF_DEFINITION_GROUP_ID:-}" && -n "${LEGAL_ENTITY_ID:-}" ]]; then
  if [[ -n "${DMF_PACKAGE_URL:-}" ]]; then
    echo "==> ImportFromPackageAsync (submits real import — ensure this is allowed in your environment)"
    exec_id="${DMF_EXECUTION_ID_INPUT:-}"
    import_json="$(dmf_post ImportFromPackageAsync "$(python3 - <<PY
import json
print(json.dumps({
  "packageUrl": "${DMF_PACKAGE_URL}",
  "definitionGroupId": "${DMF_DEFINITION_GROUP_ID}",
  "executionId": "${exec_id}",
  "execute": True,
  "overwrite": False,
  "legalEntityId": "${LEGAL_ENTITY_ID}",
}))
PY
)")"
    echo "OK: import submitted."
    echo "$import_json"
    exit 0
  fi
  if [[ -n "${DMF_PACKAGE_NAME:-}" ]]; then
    echo "==> ExportToPackage (submits real export — ensure this is allowed in your environment)"
    exec_id="${DMF_EXECUTION_ID_INPUT:-}"
    export_json="$(dmf_post ExportToPackage "$(python3 - <<PY
import json
print(json.dumps({
  "definitionGroupId": "${DMF_DEFINITION_GROUP_ID}",
  "packageName": "${DMF_PACKAGE_NAME}",
  "executionId": "${exec_id}",
  "reExecute": True,
  "legalEntityId": "${LEGAL_ENTITY_ID}",
}))
PY
)")"
    echo "OK: export submitted."
    echo "$export_json"
    exit 0
  fi
fi

if [[ -n "${D365_BATCH_JOB_ID:-}" ]]; then
  echo "==> SetBatchJobToWaiting (batchJobId=${D365_BATCH_JOB_ID})"
  queue_json="$(curl -sS -X POST \
    -H "Authorization: Bearer ${ACCESS_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "{\"batchJobId\":${D365_BATCH_JOB_ID}}" \
    "${ENV_URL}/data/BatchJobs/Microsoft.Dynamics.DataEntities.SetBatchJobToWaiting")"
  echo "$queue_json"
  echo "==> GET BatchJobs(${D365_BATCH_JOB_ID})"
  status_json="$(curl -sS \
    -H "Authorization: Bearer ${ACCESS_TOKEN}" \
    -H "Accept: application/json" \
    "${ENV_URL}/data/BatchJobs(${D365_BATCH_JOB_ID})")"
  echo "$status_json"
  exit 0
fi

echo "Skipping DMF/batch OData actions."
echo "  DMF: set DMF_EXECUTION_ID or import/export variables"
echo "  Batch: set D365_BATCH_JOB_ID (optional — will queue the job in F&O)"
exit 0