#!/usr/bin/env python3
"""Build MULE.ctmai.template.json — single REST job: POST trigger + GET poll (IFAAF + IFADF)."""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from toolkit.ifa_decode import DEFAULT_MEDIA, load_plugin

HERE = pathlib.Path(__file__).resolve().parent


def _normalize_headers_pairs(cmd: dict) -> None:
    pairs: list[dict] = []
    for hp in cmd.get("headersPairs") or []:
        key = hp.get("key") or hp.get("name")
        if not key:
            continue
        val = hp.get("value", "")
        if not any(p.get("key") == key and p.get("value") == val for p in pairs):
            pairs.append({"key": key, "value": val})
    if pairs:
        cmd["headersPairs"] = pairs


def _json_extract_block(aaf_block: dict, param_name: str, element_path: str) -> dict:
    """Clone a full IFAAF extractInfo block (import validator requires all top-level fields)."""
    block = copy.deepcopy(aaf_block)
    block["elementPath"] = element_path
    block["extractFrom"] = "BODY"
    block["responseContentType"] = "JSON"
    block["httpCode"] = block.get("httpCode") or "any"
    block["operator"] = block.get("operator") or "any"
    for ds in block.get("doSection", []) or []:
        ed = ds.get("extHandleData", {}).get("extractData", {})
        ed["keepParamName"] = param_name
        ed["keepParamInOutput"] = True
        ed["keepExtracted"] = True
        ed.pop("elementPath", None)
        ed.pop("responseContentType", None)
    return block


def _scrub_rest_url_entry(ru: dict) -> None:
    auth = ru.setdefault("restAuthentication", {})
    if auth.get("restEndpoint") in ("{{databricks_url}}", ""):
        auth["restEndpoint"] = "https://{{mule_base_url}}"
    oauth = auth.get("oauthAuthentication") or {}
    if "databricks" in (oauth.get("oauthBody") or ""):
        oauth["oauthBody"] = (
            "grant_type=client_credentials&client_id={{oauth_client_id}}"
            "&client_secret={{oauth_client_secret}}"
        )


def build_template(adf: dict, aaf: dict, dbx: dict) -> dict:
    adf_pre = adf["app"]["executionTypes"][0]["ops"][0]["cmds"][0]
    aaf_execute = aaf["app"]["executionTypes"][0]["ops"][1]
    aaf_submit = aaf_execute["cmds"][0]
    aaf_kill = aaf_execute["cmds"][1]
    aaf_poll = aaf_execute["cmds"][2]

    rest_urls = copy.deepcopy(dbx["app"]["restURLs"][:2])
    for ru in rest_urls:
        ru["restName"] = (
            "MuleAuth" if ru.get("restAuthentication", {}).get("authenticationTypeName") == "oauth2" else "MuleRuntime"
        )
        ru["restURL"] = "https://{{mule_base_url}}"
        ru["restEndpoint"] = "https://{{mule_base_url}}"
        _scrub_rest_url_entry(ru)
        oauth = ru.get("restAuthentication", {}).get("oauthAuthentication")
        if oauth:
            oauth["oauth2APIAuthorizationEndpoint"] = "{{oauth_token_url}}"
            oauth["oauth2ClientId"] = "{{oauth_client_id}}"
            oauth["oauth2ClientSecret"] = "{{oauth_client_secret}}"
            oauth["oauth2tokenParamName"] = "MULE_ACCESS_TOKEN"

    pre_cmd = copy.deepcopy(adf_pre)
    pre_cmd["restName"] = "MuleAuth"
    pre_cmd["restURLPath"] = "{{oauth_token_path}}"
    pre_cmd["restEndpoint"] = "{{oauth_token_url}}"
    pre_cmd["desc"] = "Optional Anypoint OAuth (enable pre-execute only if using client credentials)"
    pre_cmd["stepConditional"] = False
    pre_cmd["ConditionSteps"] = []
    pre_cmd.pop("bodyBase64", None)
    for ei in pre_cmd.get("extractInfo", []) or []:
        for ds in ei.get("doSection", []) or []:
            ed = ds.get("extHandleData", {}).get("extractData", {})
            if ed.get("keepParamName"):
                ed["keepParamName"] = "MULE_ACCESS_TOKEN"

    submit_cmd = copy.deepcopy(aaf_submit)
    submit_cmd["httpMethod"] = "POST"
    submit_cmd["restName"] = "MuleRuntime"
    submit_cmd["restURLPath"] = "{{mule_trigger_path}}"
    submit_cmd["restEndpoint"] = "https://{{mule_base_url}}"
    submit_cmd["name"] = "Trigger Mule flow (Pattern A)"
    submit_cmd["body"] = '{"payload":{"source":"control-m","orderDate":"{{$ODATE}}"}}'
    submit_cmd.pop("bodyBase64", None)
    submit_cmd["restURL"] = "https://{{mule_base_url}}"
    submit_cmd["ConditionSteps"] = []
    submit_cmd["stepConditional"] = False
    submit_cmd["headersPairs"] = list(submit_cmd.get("headersPairs") or [])
    submit_cmd["headersPairs"].append(
        {"key": "X-Correlation-Id", "value": "{{idempotency_token}}"}
    )
    _normalize_headers_pairs(submit_cmd)
    submit_ref = aaf_submit["extractInfo"][0]
    submit_cmd["extractInfo"] = [
        _json_extract_block(submit_ref, "MULE_CORRELATION_ID", "$.correlationId")
    ]
    submit_cmd["nrOfRetries"] = "{{attempt_reruns}}"
    submit_cmd["rerunInterval"] = "{{rerun_interval}}"
    submit_cmd["http_codes"] = "{{http_codes}}"

    poll_cmd = copy.deepcopy(aaf_poll)
    poll_cmd["httpMethod"] = "GET"
    poll_cmd["restName"] = "MuleRuntime"
    poll_cmd["restURLPath"] = "{{mule_status_path}}/{{MULE_CORRELATION_ID}}"
    poll_cmd["name"] = "Poll Mule run status (Pattern B)"
    poll_cmd["desc"] = "Poll until terminal status; tune JsonPath to customer API"
    poll_ref = aaf_poll["extractInfo"][0]
    poll_cmd["extractInfo"] = [
        _json_extract_block(poll_ref, "MULE_RUN_STATUS", "$.status")
    ]
    poll_cmd["nrOfRetries"] = "{{poll_attempts}}"
    poll_cmd["rerunInterval"] = "{{poll_interval_sec}}"
    poll_cmd["http_codes"] = "{{http_codes}}"
    poll_cmd["RerunStepPairs"] = [{"type": "httpCode", "operator": "eq", "value": "200"}]
    poll_cmd["restURL"] = "https://{{mule_base_url}}"
    poll_cmd["restEndpoint"] = "https://{{mule_base_url}}"
    _normalize_headers_pairs(poll_cmd)

    kill_cmd = copy.deepcopy(aaf_kill)
    kill_cmd["restName"] = "MuleRuntime"
    kill_cmd["restURL"] = "https://{{mule_base_url}}"
    kill_cmd["restEndpoint"] = "https://{{mule_base_url}}"
    kill_cmd["restURLPath"] = "{{mule_status_path}}/{{MULE_CORRELATION_ID}}"
    kill_cmd["name"] = "Manual abort operation"
    kill_cmd["desc"] = "Optional abort; tune path to customer cancel API"

    aaf_app = aaf["app"]
    app = copy.deepcopy(aaf_app)
    app.update(
        {
            "name": "MULE12012026",
            "displayName": "MuleSoft Anypoint Flow",
            "desc": "Single job type: REST POST trigger + GET poll (IFAAF op layout). Tune paths when OpenAPI is known.",
            "lastModified": "December 2, 2026",
            "deploymentVersion": 1,
            "restURLs": rest_urls,
            "appGrpName": "MuleSoft",
            "executionTypes": [
                {
                    "executionTypeName": "default",
                    "ops": [
                        {"type": "pre-execute", "isEnabled": False, "cmds": [pre_cmd]},
                        {
                            "type": "execute",
                            "isEnabled": True,
                            "cmds": [submit_cmd, kill_cmd, poll_cmd],
                        },
                    ],
                }
            ],
        }
    )
    app.pop("params", None)
    for stale in ("newAndNotSaved",):
        app.pop(stale, None)
    return {"app": app, "WSDLS": []}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--media", type=pathlib.Path, default=DEFAULT_MEDIA)
    parser.add_argument("-o", type=pathlib.Path, default=HERE / "MULE.ctmai.template.json")
    args = parser.parse_args()
    adf = load_plugin(args.media, "IFADF.1.0.08_f375", "ADF.ctmai")
    aaf = load_plugin(args.media, "IFAAF.1.0.06_c196", "AAF.ctmai")
    dbx = load_plugin(args.media, "IFDBX.1.0.10_DataBricks_14d7", "DBX.ctmai")
    payload = build_template(adf, aaf, dbx)
    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(args.o, args.o.stat().st_size)


if __name__ == "__main__":
    main()