#!/usr/bin/env bash
# Validate Entra client-credentials token for Azure Resource Manager (Control-M ADF plugin).
# Set TENANT_ID, CLIENT_ID, CLIENT_SECRET. Optionally set subscription/RG/factory/pipeline for az create-run.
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

echo "==> Requesting access token (scope: https://management.azure.com/.default)"
response="$(
  curl -sS -X POST "https://login.microsoftonline.com/${TENANT_ID}/oauth2/v2.0/token" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "client_id=${CLIENT_ID}" \
    -d "client_secret=${CLIENT_SECRET}" \
    -d "grant_type=client_credentials" \
    -d "scope=https%3A%2F%2Fmanagement.azure.com%2F.default"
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

echo "OK: access_token received."

if [[ -z "${AZURE_SUBSCRIPTION_ID:-}" || -z "${ADF_RESOURCE_GROUP:-}" || -z "${ADF_FACTORY_NAME:-}" || -z "${ADF_PIPELINE_NAME:-}" ]]; then
  echo "Skipping pipeline create-run (set AZURE_SUBSCRIPTION_ID, ADF_RESOURCE_GROUP, ADF_FACTORY_NAME, ADF_PIPELINE_NAME to enable)."
  exit 0
fi

if ! command -v az >/dev/null 2>&1; then
  echo "WARN: Azure CLI (az) not found; cannot run pipeline create-run."
  exit 0
fi

echo "==> az login --service-principal"
az login --service-principal -u "$CLIENT_ID" -p "$CLIENT_SECRET" --tenant "$TENANT_ID" --output none
az account set --subscription "$AZURE_SUBSCRIPTION_ID"

echo "==> az datafactory pipeline create-run"
run_json="$(az datafactory pipeline create-run \
  --resource-group "$ADF_RESOURCE_GROUP" \
  --factory-name "$ADF_FACTORY_NAME" \
  --name "$ADF_PIPELINE_NAME" \
  --only-show-errors)"
echo "OK: pipeline run submitted."
echo "$run_json"