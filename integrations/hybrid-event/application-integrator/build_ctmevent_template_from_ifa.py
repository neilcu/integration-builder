#!/usr/bin/env python3
"""Build CTMEVENT.ctmai.template.json — minimal Automation API ops + IFAAF import metadata."""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys
import uuid

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from toolkit.ifa_decode import DEFAULT_MEDIA, load_plugin

HERE = pathlib.Path(__file__).resolve().parent

CTMEVENT_APP_UUID = "a6d4a1ea-1797-46a3-8f40-149e874cbd2d"

AGENT_MEDIA = pathlib.Path(
    "/Users/neilc/Library/Application Support/Cursor/AgentStores/"
    "cursor_agent_stores/bc-4e35f957-01ad-47f5-84e7-6dd3d2e2e9d1/files/media"
)

CTMEVENT_PARAMS = [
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

CTMEVENT_RUNTIME_DIC = [
    {"name": "SYSTEM_VARIABLES", "casesNumber": 2},
    {"name": "WIRE_EVENT", "casesNumber": 2},
    {"name": "API_TOKEN", "casesNumber": 1},
]

AIRFLOW_NEEDLES = (
    "AirFlow",
    "DAG_",
    "ACCESS_TOKEN",
    "/api/v1/dags",
    "/api/v2/dags",
    "Initiate DAG",
    "RERUNDAGID",
    "DAGNAME",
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


def sync_rest_headers(cmd: dict) -> None:
    pairs = cmd.get("headersPairs") or []
    if pairs:
        cmd["headers"] = "&".join(
            f"{p['key']}={p['value']}" for p in pairs if p.get("key")
        )
    else:
        cmd["headers"] = ""


def scrub_ifaaf_rest_shell(base: dict) -> dict:
    cmd = copy.deepcopy(base)
    cmd["restURL"] = ""
    cmd["restURLPath"] = ""
    cmd["restEndpoint"] = ""
    cmd["headers"] = ""
    cmd["headersPairs"] = []
    cmd["body"] = ""
    cmd["bodyBase64"] = ""
    cmd["extractInfo"] = []
    cmd["stepConditional"] = False
    cmd["ConditionSteps"] = []
    cmd["restAuthentication"] = {
        "authStatus": "disabled",
        "authenticationTypeName": "none",
        "isPreemptive": False,
    }
    cmd["overrideConnection"] = True
    cmd["setCookie"] = False
    return cmd


def finalize_rest_cmd(cmd: dict) -> None:
    endpoint = cmd.get("restEndpoint") or ""
    cmd["restURL"] = endpoint
    sync_rest_headers(cmd)


def login_cmd(base: dict) -> dict:
    cmd = scrub_ifaaf_rest_shell(base)
    cmd["name"] = "Control-M session login"
    cmd["desc"] = "POST /automation-api/session/login; stores Bearer token in api_token"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "POST"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = "/automation-api/session/login"
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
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
                            "keepParamName": "api_token",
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
    finalize_rest_cmd(cmd)
    return cmd


def add_event_cmd(base: dict) -> dict:
    cmd = scrub_ifaaf_rest_shell(base)
    cmd["name"] = "Add global event (Automation API)"
    cmd["desc"] = "POST /automation-api/run/event/{server} — BMC Run service addEvent"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "POST"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = "/automation-api/run/event/{{ctm_server}}"
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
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
        {"key": "Authorization", "value": "Bearer {{api_token}}"},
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
    finalize_rest_cmd(cmd)
    return cmd


def delete_event_cmd(base: dict) -> dict:
    cmd = scrub_ifaaf_rest_shell(base)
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
        {"key": "Authorization", "value": "Bearer {{api_token}}"},
        {"key": "x-api-key", "value": "{{api_token}}"},
    ]
    cmd["bodyType"] = "Text"
    cmd["body"] = ""
    cmd["extractInfo"] = []
    finalize_rest_cmd(cmd)
    return cmd


def logout_cmd(base: dict) -> dict:
    cmd = scrub_ifaaf_rest_shell(base)
    cmd["name"] = "Control-M session logout"
    cmd["desc"] = "POST /automation-api/session/logout when session auth was used"
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["httpMethod"] = "POST"
    cmd["restName"] = "ControlMEmApi"
    cmd["restURLPath"] = "/automation-api/session/logout"
    cmd["restEndpoint"] = "https://{{ctm_em_api_base}}"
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
        {"key": "Authorization", "value": "Bearer {{api_token}}"},
        {"key": "x-api-key", "value": "{{api_token}}"},
    ]
    cmd["body"] = ""
    cmd["extractInfo"] = []
    finalize_rest_cmd(cmd)
    return cmd


def build_execution_type_params(aaf: dict) -> list[dict]:
    """IFA form rows for connection profile + job fields (no Airflow names)."""
    src = aaf["app"]["executionTypes"][0]["params"]
    by_name = {p["name"]: p for p in src}
    shell = by_name["dagname"]

    def mk(name: str, label: str) -> dict:
        p = copy.deepcopy(shell)
        p["name"] = name
        p["label"] = label
        p["uid"] = str(uuid.uuid4())
        return p

    keep = [copy.deepcopy(by_name[n]) for n in ("ConnectionTimeout", "CON_PRO", "SYSTEM_VARIABLES")]
    fields = [
        ("ctm_em_api_base", "EM API base URL"),
        ("api_user", "API user"),
        ("api_password", "API password"),
        ("api_token", "API token"),
        ("auth_mode", "Auth mode (session|apikey)"),
        ("global_prefix", "Global prefix"),
        ("event_name", "Event name"),
        ("event_date", "Event date"),
        ("operation", "Operation (add|delete)"),
        ("ctm_server", "Control-M/Server"),
        ("WIRE_EVENT", "Published event (output)"),
    ]
    return [mk(n, label) for n, label in fields] + keep


IFA_APP_META_KEYS = (
    "factoryOptions",
    "outputSettingElement",
    "icon",
    "version",
    "deploymentVersion",
    "annotation",
    "active",
    "continueMonitoring",
    "isCpTestEnabled",
    "newAndNotSaved",
    "simluationHost",
    "defaultType",
    "wsdlURLs",
    "runtimeParams",
)


def build_template(aaf: dict) -> dict:
    """Minimal REST ops; IFAAF designer/import metadata only (no factory placeholder ops)."""
    manual = find_cmd(aaf, "Manual JSON - V2")
    ref_app = aaf["app"]

    app: dict = {k: copy.deepcopy(ref_app[k]) for k in IFA_APP_META_KEYS if k in ref_app}
    app.update(
        {
            "name": "CTMEVENT12122026",
            "uuid": CTMEVENT_APP_UUID,
            "displayName": "Control-M Publish Global Event",
            "appGrpName": "Control-M",
            "appGrpEmail": ref_app.get("appGrpEmail", ""),
            "desc": (
                "Automation API global event publisher: POST or DELETE "
                "/automation-api/run/event/{ctm_server} (add|delete). "
                "Matches hybrid-event Postman collection."
            ),
            "lastModified": "December 12, 2026",
            "params": copy.deepcopy(CTMEVENT_PARAMS),
            "runtimeParameterDic": copy.deepcopy(CTMEVENT_RUNTIME_DIC),
            "dependencyConditions": [],
            "cpDependencyConditions": [],
            "restURLs": [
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
            ],
            "executionTypes": [
                {
                    "executionTypeName": "default",
                    "params": build_execution_type_params(aaf),
                    "opsCP": [],
                    "ops": [
                        {
                            "type": "pre-execute",
                            "isEnabled": True,
                            "cmds": [login_cmd(manual)],
                        },
                        {
                            "type": "execute",
                            "isEnabled": True,
                            "cmds": [add_event_cmd(manual)],
                        },
                        {
                            "type": "execute",
                            "isEnabled": True,
                            "cmds": [delete_event_cmd(manual)],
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
    )
    return {"app": app, "WSDLS": copy.deepcopy(aaf.get("WSDLS", []))}


def validate_template(payload: dict) -> None:
    blob = json.dumps(payload)
    for needle in AIRFLOW_NEEDLES:
        if needle in blob:
            raise SystemExit(f"refusing to write template: found disallowed string {needle!r}")
    if "Reserved factory" in blob:
        raise SystemExit("refusing to write template: found Reserved factory placeholder ops")
    ops = payload["app"]["executionTypes"][0]["ops"]
    if len(ops) != 4:
        raise SystemExit(f"expected 4 ops, got {len(ops)}")
    names = [c.get("name") for op in ops for c in op.get("cmds", [])]
    expected = {
        "Control-M session login",
        "Add global event (Automation API)",
        "Delete global event (Automation API)",
        "Control-M session logout",
    }
    if set(names) != expected:
        raise SystemExit(f"unexpected step names: {names}")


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
    validate_template(payload)
    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ops = payload["app"]["executionTypes"][0]["ops"]
    print(f"media={media}")
    print(args.o, args.o.stat().st_size, "ops", len(ops))


if __name__ == "__main__":
    main()