#!/usr/bin/env python3
"""Patch IFAHD baseline JSON → CTMEVENT plugin (microfocus patch_mfl_* pattern)."""

from __future__ import annotations

import base64
import copy
import json
import pathlib
import uuid

HERE = pathlib.Path(__file__).resolve().parent
BASE_JSON = HERE / "reference" / "IFAHD.1.0.00.base.json"

CTMEVENT_APP_NAME = "CTMEVENT12122026"
CTMEVENT_APP_UUID = "a6d4a1ea-1797-46a3-8f40-149e874cbd2d"
CTMEVENT_DISPLAY = "Control-M Publish Global Event"
CTMEVENT_AIF_VERSION = "1.0.01"


def _find_rest_cmd(ops: list, *, method: str = "POST") -> dict:
    for op in ops:
        for cmd in op.get("cmds", []) or []:
            if cmd.get("type") == "REST" and cmd.get("httpMethod") == method:
                return copy.deepcopy(cmd)
    raise KeyError(f"no REST {method} cmd in baseline")


def _sync_headers(cmd: dict) -> None:
    pairs = cmd.get("headersPairs") or []
    cmd["headers"] = (
        "&".join(f"{p['key']}={p['value']}" for p in pairs if p.get("key")) if pairs else ""
    )


def _sync_body(cmd: dict) -> None:
    """IFAHD POST template leaves bodyBase64 as {{parameters}}; keep it aligned with body."""
    body = cmd.get("body") or ""
    if body:
        cmd["bodyBase64"] = base64.b64encode(body.encode("utf-8")).decode("ascii")
    else:
        cmd["bodyBase64"] = ""


def _neutralize_rest_auth(cmd: dict) -> None:
    """Drop IFAHD basic-auth wiring (RESTHost / RESTUserName) — EM API uses headers + JSON body."""
    auth = cmd.get("restAuthentication")
    if not isinstance(auth, dict):
        return
    endpoint = cmd.get("restEndpoint") or cmd.get("restURL") or ""
    auth.update(
        {
            "restEndpoint": endpoint,
            "authStatus": "disabled",
            "authenticationTypeName": "none",
            "isPreemptive": False,
            "restUserName": "",
            "restPassword": "",
        }
    )


def _rest_cmd(base: dict, **kwargs) -> dict:
    cmd = copy.deepcopy(base)
    cmd.update(kwargs)
    cmd["type"] = "REST"
    cmd["cmdType"] = "Exec"
    cmd["overrideConnection"] = True
    cmd["restName"] = "ControlMEmApi"
    _sync_headers(cmd)
    _sync_body(cmd)
    _neutralize_rest_auth(cmd)
    return cmd


def _login_cmd(base: dict) -> dict:
    return _rest_cmd(
        base,
        name="Control-M session login",
        desc="POST /automation-api/session/login",
        httpMethod="POST",
        restEndpoint="https://{{ctm_em_api_base}}",
        restURL="https://{{ctm_em_api_base}}",
        restURLPath="/automation-api/session/login",
        bodyType="Text",
        body='{"username":"{{api_user}}","password":"{{api_password}}"}',
        headersPairs=[{"key": "Content-Type", "value": "application/json"}],
        handleRc=True,
        defaultJobStatus="0",
        stepConditional=True,
        ConditionSteps=[
            {
                "stepConditionOption": "valueOfParam",
                "stepConditionParam": "auth_mode",
                "stepConditionOperator": "eq",
                "stepConditionValue": "session",
            }
        ],
        extractInfo=[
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
        ],
    )


def _add_cmd(base: dict) -> dict:
    return _rest_cmd(
        base,
        name="Add global event (Automation API)",
        desc="POST /automation-api/run/event/{server}",
        httpMethod="POST",
        restEndpoint="https://{{ctm_em_api_base}}",
        restURL="https://{{ctm_em_api_base}}",
        restURLPath="/automation-api/run/event/{{ctm_server}}",
        bodyType="Text",
        body='{"name":"{{global_prefix}}/{{event_name}}","date":"{{event_date}}"}',
        headersPairs=[
            {"key": "Content-Type", "value": "application/json"},
            {"key": "Authorization", "value": "Bearer {{api_token}}"},
            {"key": "x-api-key", "value": "{{api_token}}"},
        ],
        handleRc=True,
        defaultJobStatus="0",
        stepConditional=True,
        ConditionSteps=[
            {
                "stepConditionOption": "valueOfParam",
                "stepConditionParam": "operation",
                "stepConditionOperator": "eq",
                "stepConditionValue": "add",
            }
        ],
        extractInfo=[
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
        ],
    )


def _delete_cmd(base: dict) -> dict:
    return _rest_cmd(
        base,
        name="Delete global event (Automation API)",
        desc="DELETE /automation-api/run/event/{server}/{name}/{date}",
        httpMethod="DELETE",
        restEndpoint="https://{{ctm_em_api_base}}",
        restURL="https://{{ctm_em_api_base}}",
        restURLPath=(
            "/automation-api/run/event/{{ctm_server}}/"
            "{{global_prefix}}%2F{{event_name}}/{{event_date}}"
        ),
        headersPairs=[
            {"key": "Authorization", "value": "Bearer {{api_token}}"},
            {"key": "x-api-key", "value": "{{api_token}}"},
        ],
        body="",
        extractInfo=[],
        handleRc=True,
        defaultJobStatus="0",
        stepConditional=True,
        ConditionSteps=[
            {
                "stepConditionOption": "valueOfParam",
                "stepConditionParam": "operation",
                "stepConditionOperator": "eq",
                "stepConditionValue": "delete",
            }
        ],
    )


def _logout_cmd(base: dict) -> dict:
    return _rest_cmd(
        base,
        name="Control-M session logout",
        desc="POST /automation-api/session/logout",
        httpMethod="POST",
        restEndpoint="https://{{ctm_em_api_base}}",
        restURL="https://{{ctm_em_api_base}}",
        restURLPath="/automation-api/session/logout",
        headersPairs=[
            {"key": "Authorization", "value": "Bearer {{api_token}}"},
            {"key": "x-api-key", "value": "{{api_token}}"},
        ],
        body="",
        extractInfo=[],
        handleRc=False,
        stepConditional=True,
        ConditionSteps=[
            {
                "stepConditionOption": "valueOfParam",
                "stepConditionParam": "auth_mode",
                "stepConditionOperator": "eq",
                "stepConditionValue": "session",
            }
        ],
    )


def _execution_type_params(baseline_params: list[dict]) -> list[dict]:
    by = {p["name"]: p for p in baseline_params}

    def remap_con(template: dict, name: str, label: str, *, field_type: str | None = None) -> dict:
        p = copy.deepcopy(template)
        p["name"] = name
        p["label"] = label
        p["group"] = "con"
        p["uid"] = str(uuid.uuid4())
        if field_type:
            p["type"] = field_type
        return p

    def mk_form(name: str, label: str, *, default: str | None = None) -> dict:
        p = copy.deepcopy(by["parameters"])
        p["name"] = name
        p["label"] = label
        p["group"] = "form"
        p["type"] = "textbox"
        p["uid"] = str(uuid.uuid4())
        p.pop("isMandatory", None)
        if default is not None:
            p["defaultValue"] = default
        return p

    auth_mode = copy.deepcopy(by["tolerance"])
    auth_mode.update(
        {
            "name": "auth_mode",
            "label": "Authentication mode",
            "group": "con",
            "type": "select",
            "uid": str(uuid.uuid4()),
            "options": [
                {"name": "API key", "value": "apikey"},
                {"name": "Session (user/password)", "value": "session"},
            ],
            "defaultValue": "apikey",
            "defaultValueIndex": 0,
        }
    )

    out_shell = by.get("JOB_EXECUTION_STATUS") or by.get("BATCH_ID")
    wire = copy.deepcopy(out_shell)
    wire["name"] = "WIRE_EVENT"
    wire["label"] = "Published event"
    wire["uid"] = str(uuid.uuid4())
    wire["group"] = "output"
    wire["sourceStep"] = "execute"

    prop = 10
    form_fields = []
    for field in (
        ("global_prefix", "Global prefix", "HYBRID"),
        ("event_name", "Event name", None),
        ("event_date", "Event date", "ODAT"),
        ("operation", "Operation (add|delete)", "add"),
        ("ctm_server", "Control-M/Server", None),
    ):
        p = mk_form(field[0], field[1], default=field[2])
        prop += 1
        p["PropertyName"] = f"Prop{prop}"
        form_fields.append(p)

    con = [
        remap_con(by["RESTHost"], "ctm_em_api_base", "EM Automation API base URL"),
        remap_con(by["RESTUserName"], "api_user", "API user"),
        remap_con(by["RESTPassword"], "api_password", "API password", field_type="password"),
        remap_con(by["RESTPassword"], "api_token", "API token", field_type="password"),
        auth_mode,
        remap_con(by["timeout"], "timeout", "Connection Timeout"),
    ]
    form = [copy.deepcopy(by["CON_PRO"]), *form_fields]
    sys_out = copy.deepcopy(out_shell)
    sys_out["name"] = "SYSTEM_VARIABLES"
    sys_out["label"] = "System Variables"
    sys_out["uid"] = str(uuid.uuid4())
    output = [sys_out, wire]
    return con + form + output


def patch(data: dict) -> dict:
    data = copy.deepcopy(data)
    app = data["app"]
    et = app["executionTypes"][0]
    post_base = _find_rest_cmd(et["ops"], method="POST")

    app.update(
        {
            "name": CTMEVENT_APP_NAME,
            "uuid": CTMEVENT_APP_UUID,
            "displayName": CTMEVENT_DISPLAY,
            "appGrpName": "Control-M",
            "desc": (
                "Automation API global event add/delete. Connection profile holds "
                "base URL and credentials; jobs set event name/prefix/operation."
            ),
            "lastModified": "December 12, 2026",
            "params": [],
            "runtimeParameterDic": [{"name": "WIRE_EVENT", "casesNumber": 2}],
            "restURLs": [
                {
                    "restName": "ControlMEmApi",
                    "restURL": "https://{{ctm_em_api_base}}",
                    "restEndpoint": "https://{{ctm_em_api_base}}",
                    "httpMethods": ["GET", "POST", "DELETE", "PUT", "PATCH"],
                    "restAuthentication": {
                        "authStatus": "disabled",
                        "authenticationTypeName": "none",
                        "isPreemptive": False,
                        "gcpServiceAccountKey": "",
                    },
                }
            ],
        }
    )
    fo = app.get("factoryOptions") or {}
    fo["aifVersion"] = CTMEVENT_AIF_VERSION
    app["factoryOptions"] = fo

    et["params"] = _execution_type_params(et["params"])
    et["ops"] = [
        {"type": "pre-execute", "isEnabled": True, "cmds": [_login_cmd(post_base)]},
        {"type": "execute", "isEnabled": True, "cmds": [_add_cmd(post_base)]},
        {"type": "execute", "isEnabled": True, "cmds": [_delete_cmd(post_base)]},
        {"type": "post-execute", "isEnabled": True, "cmds": [_logout_cmd(post_base)]},
    ]
    et["opsCP"] = et.get("opsCP") or []
    return data


def load_baseline(path: pathlib.Path = BASE_JSON) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    import sys

    src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else BASE_JSON
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "CTMEVENT.plugin.json"
    patched = patch(load_baseline(src))
    out.write_text(json.dumps(patched, indent=2), encoding="utf-8")
    print(f"patched {src} -> {out}")


if __name__ == "__main__":
    main()