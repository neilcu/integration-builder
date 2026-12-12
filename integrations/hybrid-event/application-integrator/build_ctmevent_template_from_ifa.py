#!/usr/bin/env python3
"""Build CTMEVENT.ctmai.template.json from IFAAF REST cmd shell + EM Automation API paths."""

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

AGENT_MEDIA = pathlib.Path(
    "/Users/neilc/Library/Application Support/Cursor/AgentStores/"
    "cursor_agent_stores/bc-4e35f957-01ad-47f5-84e7-6dd3d2e2e9d1/files/media"
)


def pick_media(explicit: pathlib.Path | None) -> pathlib.Path:
    if explicit is not None:
        return explicit
    if AGENT_MEDIA.is_dir():
        return AGENT_MEDIA
    return DEFAULT_MEDIA


def find_cmd(aaf: dict, name: str) -> dict:
    for op in aaf["app"]["executionTypes"][0]["ops"]:
        for cmd in op.get("cmds", []) or []:
            if cmd.get("name") == name:
                return cmd
    raise KeyError(name)


def login_cmd(base: dict) -> dict:
    cmd = copy.deepcopy(base)
    cmd["name"] = "Control-M session login"
    cmd["desc"] = "POST /automation-api/session/login; stores Bearer token in CTM_API_TOKEN"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "POST"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = "/automation-api/session/login"
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
    cmd["overrideConnection"] = True
    cmd["restAuthentication"] = {
        "authStatus": "disabled",
        "authenticationTypeName": "none",
        "isPreemptive": False,
    }
    cmd["headersPairs"] = [{"key": "Content-Type", "value": "application/json"}]
    cmd["bodyType"] = "Text"
    cmd["body"] = '{"username":"{{api_user}}","password":"{{api_password}}"}'
    cmd["handleRc"] = True
    cmd["defaultJobStatus"] = "0"
    cmd["stepConditional"] = True
    cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionParam": "auth_mode",
            "stepConditionOperator": "eq",
            "stepConditionValue": "session",
        }
    ]
    cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "ctmevent-session-token",
                    "extHandleData": {
                        "extractData": {
                            "keepExtracted": True,
                            "keepParamName": "CTM_API_TOKEN",
                            "keepParamEncrypt": True,
                            "elementPath": "token",
                            "responseContentType": "JSON",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]
    return cmd


def add_event_cmd(base: dict) -> dict:
    cmd = copy.deepcopy(base)
    cmd["name"] = "Add global event (Automation API)"
    cmd["desc"] = "POST /automation-api/run/event/{server} — BMC Run service addEvent"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "POST"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = "/automation-api/run/event/{{ctm_server}}"
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
    cmd["overrideConnection"] = True
    cmd["handleRc"] = True
    cmd["defaultJobStatus"] = "0"
    cmd["stepConditional"] = True
    cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionParam": "operation",
            "stepConditionOperator": "eq",
            "stepConditionValue": "add",
        }
    ]
    cmd["headersPairs"] = [
        {"key": "Content-Type", "value": "application/json"},
        {"key": "Authorization", "value": "Bearer {{CTM_API_TOKEN}}"},
        {"key": "x-api-key", "value": "{{api_token}}"},
    ]
    cmd["bodyType"] = "Text"
    cmd["body"] = (
        '{"name":"{{global_prefix}}/{{event_name}}","date":"{{event_date}}"}'
    )
    cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "ctmevent-published-name",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "WIRE_EVENT",
                            "keepParamInOutput": True,
                            "elementPath": "$.message",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]
    return cmd


def delete_event_cmd(base: dict) -> dict:
    cmd = copy.deepcopy(base)
    cmd["name"] = "Delete global event (Automation API)"
    cmd["desc"] = "DELETE /automation-api/run/event/{server}/{name}/{date}"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "DELETE"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = (
        "/automation-api/run/event/{{ctm_server}}/{{global_prefix}}%2F{{event_name}}/{{event_date}}"
    )
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
    cmd["overrideConnection"] = True
    cmd["handleRc"] = True
    cmd["defaultJobStatus"] = "0"
    cmd["stepConditional"] = True
    cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionParam": "operation",
            "stepConditionOperator": "eq",
            "stepConditionValue": "delete",
        }
    ]
    cmd["headersPairs"] = [
        {"key": "Authorization", "value": "Bearer {{CTM_API_TOKEN}}"},
        {"key": "x-api-key", "value": "{{api_token}}"},
    ]
    cmd["bodyType"] = "Text"
    cmd["body"] = ""
    cmd["extractInfo"] = []
    return cmd


def logout_cmd(base: dict) -> dict:
    cmd = copy.deepcopy(base)
    cmd["name"] = "Control-M session logout"
    cmd["desc"] = "POST /automation-api/session/logout when session auth was used"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "POST"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = "/automation-api/session/logout"
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
    cmd["overrideConnection"] = True
    cmd["handleRc"] = False
    cmd["stepConditional"] = True
    cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionParam": "auth_mode",
            "stepConditionOperator": "eq",
            "stepConditionValue": "session",
        }
    ]
    cmd["headersPairs"] = [
        {"key": "Authorization", "value": "Bearer {{CTM_API_TOKEN}}"},
    ]
    cmd["body"] = ""
    cmd["extractInfo"] = []
    return cmd


def build_template(aaf: dict) -> dict:
    manual = find_cmd(aaf, "Manual JSON - V2")

    rest_urls = [
        {
            "restName": "ControlMEmApi",
            "restURL": "https://{{ctm_em_api_base}}",
            "httpMethods": ["GET", "POST", "DELETE", "PUT", "PATCH"],
            "restEndpoint": "https://{{ctm_em_api_base}}",
            "restAuthentication": {
                "authStatus": "disabled",
                "authenticationTypeName": "none",
                "isPreemptive": False,
            },
        }
    ]

    params = [
        {
            "paramName": "global_prefix",
            "displayName": "GLOBAL_PREFIX",
            "desc": "EM global event prefix (default HYBRID). Wire name is {prefix}/{event_name}.",
        },
        {
            "paramName": "event_name",
            "displayName": "EVENT_NAME",
            "desc": "Bare event suffix (align with migrator gap names and Option A jobtype).",
        },
        {
            "paramName": "event_date",
            "displayName": "EVENT_DATE",
            "desc": "ODAT (current Control-M date), STAT, or MMDD per Automation API.",
        },
        {
            "paramName": "operation",
            "displayName": "OPERATION",
            "desc": "add or delete (run/event Automation API).",
        },
        {
            "paramName": "ctm_server",
            "displayName": "CTM_SERVER",
            "desc": "Control-M/Server hosting the event (publisher server).",
        },
        {
            "paramName": "auth_mode",
            "displayName": "AUTH_MODE",
            "desc": "session (login pre-step) or apikey (x-api-key header only).",
        },
    ]

    app = {
        "name": "CTMEVENT12122026",
        "displayName": "Control-M Publish Global Event",
        "defaultType": "REST",
        "desc": (
            "Hybrid migration bridge publisher: Automation API run/event add|delete for "
            "global conditions (PREFIX/EVENT_NAME). Pair with EM global prefix and Option A "
            "planning JSON; optionally add job out-conditions in folder JSON."
        ),
        "lastModified": "December 12, 2026",
        "version": "8.0.00.200",
        "deploymentVersion": 2,
        "wsdlURLs": [],
        "restURLs": rest_urls,
        "simluationHost": "",
        "runtimeParams": [],
        "params": params,
        "executionTypes": [
            {
                "executionTypeName": "default",
                "ops": [
                    {
                        "type": "pre-execute",
                        "isEnabled": True,
                        "cmds": [login_cmd(manual)],
                    },
                    {
                        "type": "execute",
                        "isEnabled": True,
                        "cmds": [add_event_cmd(manual), delete_event_cmd(manual)],
                    },
                    {
                        "type": "post-execute",
                        "isEnabled": True,
                        "cmds": [logout_cmd(manual)],
                    },
                ],
            }
        ],
    }
    return {"app": app, "WSDLS": []}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--media", type=pathlib.Path, default=None)
    parser.add_argument(
        "-o",
        type=pathlib.Path,
        default=HERE / "CTMEVENT.ctmai.template.json",
    )
    args = parser.parse_args()
    media = pick_media(args.media)
    aaf = load_plugin(media, "IFAAF.1.0.06_c196", "AAF.ctmai")
    payload = build_template(aaf)
    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"media={media}")
    print(args.o, args.o.stat().st_size)


if __name__ == "__main__":
    main()