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


def build_template(adf: dict, aaf: dict, dbx: dict) -> dict:
    adf_pre = adf["app"]["executionTypes"][0]["ops"][0]["cmds"][0]
    aaf_submit = aaf["app"]["executionTypes"][0]["ops"][1]["cmds"][0]
    aaf_poll = aaf["app"]["executionTypes"][0]["ops"][1]["cmds"][2]

    rest_urls = copy.deepcopy(dbx["app"]["restURLs"][:2])
    for ru in rest_urls:
        ru["restName"] = (
            "MuleAuth" if ru.get("restAuthentication", {}).get("authenticationTypeName") == "oauth2" else "MuleRuntime"
        )
        ru["restURL"] = "https://{{mule_base_url}}"
        ru["restEndpoint"] = "https://{{mule_base_url}}"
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
    pre_cmd["desc"] = "Optional Anypoint OAuth (disable pre-execute if using API key on runtime profile)"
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
    submit_cmd["headersPairs"] = list(submit_cmd.get("headersPairs") or [])
    submit_cmd["headersPairs"].append(
        {"name": "X-Correlation-Id", "value": "{{idempotency_token}}"}
    )
    submit_cmd["headersPairs"].append({"name": "Content-Type", "value": "application/json"})
    submit_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "mule-submit-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "MULE_CORRELATION_ID",
                            "keepParamInOutput": True,
                            "elementPath": "$.correlationId",
                            "responseContentType": "JSON",
                        }
                    },
                }
            ]
        }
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
    poll_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "mule-status-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "MULE_RUN_STATUS",
                            "keepParamInOutput": True,
                            "elementPath": "$.status",
                            "responseContentType": "JSON",
                        }
                    },
                }
            ]
        }
    ]
    poll_cmd["nrOfRetries"] = "{{poll_attempts}}"
    poll_cmd["rerunInterval"] = "{{poll_interval_sec}}"
    poll_cmd["http_codes"] = "{{http_codes}}"
    poll_cmd["RerunStepPairs"] = [{"type": "httpCode", "operator": "eq", "value": "200"}]

    app = {
        "name": "MULE12012026",
        "displayName": "MuleSoft Anypoint Flow",
        "defaultType": "REST",
        "desc": "Single job type: REST POST trigger + GET poll (IFAAF). Placeholder paths until customer OpenAPI.",
        "lastModified": "December 1, 2026",
        "version": "8.0.00.200",
        "deploymentVersion": 1,
        "wsdlURLs": [],
        "restURLs": rest_urls,
        "simluationHost": "",
        "runtimeParams": [],
        "params": [],
        "executionTypes": [
            {
                "executionTypeName": "default",
                "ops": [
                    {"type": "pre-execute", "isEnabled": True, "cmds": [pre_cmd]},
                    {"type": "execute", "isEnabled": True, "cmds": [submit_cmd]},
                    {"type": "execute", "isEnabled": True, "cmds": [poll_cmd]},
                ],
            }
        ],
        "appGrpName": "MuleSoft",
    }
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