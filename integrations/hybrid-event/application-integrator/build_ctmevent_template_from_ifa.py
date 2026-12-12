#!/usr/bin/env python3
"""Build CTMEVENT.ctmai.template.json — minimal Automation API ops + IFADF import metadata."""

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
# Canonical IFA reference for this plugin (see ~/Software/ctm/Int or agent-store media).
IFA_REFERENCE_STEMS = ("IFADF.1.0.08", "IFADF.1.0.08_f375")

AGENT_MEDIA = pathlib.Path(
    "/Users/neilc/Library/Application Support/Cursor/AgentStores/"
    "cursor_agent_stores/bc-4e35f957-01ad-47f5-84e7-6dd3d2e2e9d1/files/media"
)
CTM_INT_MEDIA = pathlib.Path("/Users/neilc/Software/ctm/Int")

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
    if CTM_INT_MEDIA.is_dir():
        return CTM_INT_MEDIA
    if AGENT_MEDIA.is_dir():
        return AGENT_MEDIA
    return DEFAULT_MEDIA


def load_ifadf_reference(media: pathlib.Path) -> dict:
    """Prefer Azure Data Factory IFADF (matches shipped plugins under ctm/Int)."""
    for stem in IFA_REFERENCE_STEMS:
        if (media / f"{stem}.zip").is_file():
            return load_plugin(media, stem, "ADF.ctmai")
    raise FileNotFoundError(
        f"IFADF.1.0.08 reference zip not under {media} (expected IFADF.1.0.08.zip)"
    )


REST_CMD_SHELL = "Tracking Pipeline - Man ID"


def find_cmd(ifa_ref: dict, name: str) -> dict:
    for op in ifa_ref["app"]["executionTypes"][0]["ops"]:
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


def scrub_rest_shell(base: dict) -> dict:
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
    cmd = scrub_rest_shell(base)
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
    cmd = scrub_rest_shell(base)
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
    cmd = scrub_rest_shell(base)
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
    cmd = scrub_rest_shell(base)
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


def build_execution_type_params(ifa_ref: dict) -> list[dict]:
    """IFADF param layout: auth/URL in group ``con``, job fields in ``form``, outputs in ``output``."""
    src = ifa_ref["app"]["executionTypes"][0]["params"]
    by_name = {p["name"]: p for p in src}

    def remap_con(template: dict, name: str, label: str, *, field_type: str | None = None) -> dict:
        p = copy.deepcopy(template)
        p["name"] = name
        p["label"] = label
        p["group"] = "con"
        p["uid"] = str(uuid.uuid4())
        if field_type is not None:
            p["type"] = field_type
        return p

    def mk_form(shell: dict, name: str, label: str) -> dict:
        p = copy.deepcopy(shell)
        p["name"] = name
        p["label"] = label
        p["group"] = "form"
        p["uid"] = str(uuid.uuid4())
        return p

    def mk_output(template: dict, name: str, label: str) -> dict:
        p = copy.deepcopy(template)
        p["name"] = name
        p["label"] = label
        p["group"] = "output"
        p["uid"] = str(uuid.uuid4())
        return p

    form_shell = by_name["PipelineName"]
    auth_mode = copy.deepcopy(by_name["SWITCH"])
    auth_mode["name"] = "auth_mode"
    auth_mode["label"] = "Authentication mode"
    auth_mode["group"] = "con"
    auth_mode["uid"] = str(uuid.uuid4())
    auth_mode["options"] = [
        {"name": "API key", "value": "apikey"},
        {"name": "Session (user/password)", "value": "session"},
    ]
    auth_mode["defaultValue"] = "apikey"
    auth_mode["defaultValueIndex"] = 0

    con = [
        remap_con(by_name["RESTHost"], "ctm_em_api_base", "EM Automation API base URL"),
        remap_con(by_name["tenant_id"], "api_user", "API user"),
        remap_con(by_name["client_secret"], "api_password", "API password", field_type="password"),
        remap_con(by_name["client_secret"], "api_token", "API token", field_type="password"),
        auth_mode,
        remap_con(by_name["timeout"], "timeout", "Connection Timeout"),
    ]
    form = [
        copy.deepcopy(by_name["CON_PRO"]),
        mk_form(form_shell, "global_prefix", "Global prefix"),
        mk_form(form_shell, "event_name", "Event name"),
        mk_form(form_shell, "event_date", "Event date"),
        mk_form(form_shell, "operation", "Operation (add|delete)"),
        mk_form(form_shell, "ctm_server", "Control-M/Server"),
    ]
    output = [
        mk_output(by_name["RUNID"], "WIRE_EVENT", "Published event"),
    ]
    return con + form + output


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


def build_template(ifa_ref: dict) -> dict:
    """Minimal REST ops; IFADF designer/import metadata (no factory placeholder ops)."""
    rest_shell = find_cmd(ifa_ref, REST_CMD_SHELL)
    ref_app = ifa_ref["app"]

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
                    "params": build_execution_type_params(ifa_ref),
                    "opsCP": [],
                    "ops": [
                        {
                            "type": "pre-execute",
                            "isEnabled": True,
                            "cmds": [login_cmd(rest_shell)],
                        },
                        {
                            "type": "execute",
                            "isEnabled": True,
                            "cmds": [add_event_cmd(rest_shell)],
                        },
                        {
                            "type": "execute",
                            "isEnabled": True,
                            "cmds": [delete_event_cmd(rest_shell)],
                        },
                        {
                            "type": "post-execute",
                            "isEnabled": True,
                            "cmds": [logout_cmd(rest_shell)],
                        },
                    ],
                }
            ],
        }
    )
    return {"app": app, "WSDLS": copy.deepcopy(ifa_ref.get("WSDLS", []))}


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
    et_params = payload["app"]["executionTypes"][0]["params"]
    form_names = {p["name"] for p in et_params if p.get("group") == "form"}
    con_names = {p["name"] for p in et_params if p.get("group") == "con"}
    for auth_field in ("ctm_em_api_base", "api_user", "api_password", "api_token", "auth_mode"):
        if auth_field in form_names:
            raise SystemExit(f"{auth_field} must be connection profile (con), not form")
    if "CON_PRO" not in form_names:
        raise SystemExit("missing CON_PRO form field")
    for auth_field in ("ctm_em_api_base", "api_token", "auth_mode"):
        if auth_field not in con_names:
            raise SystemExit(f"missing connection field {auth_field}")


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
    ifa_ref = load_ifadf_reference(media)
    payload = build_template(ifa_ref)
    validate_template(payload)
    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ops = payload["app"]["executionTypes"][0]["ops"]
    print(f"media={media}")
    print(args.o, args.o.stat().st_size, "ops", len(ops))


if __name__ == "__main__":
    main()