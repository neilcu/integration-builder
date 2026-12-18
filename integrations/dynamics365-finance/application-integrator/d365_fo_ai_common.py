"""Shared Application Integrator template fragments for D365 F&O plugins."""

from __future__ import annotations

import base64
import copy

BATCH_TRIGGER_PATH = "/data/BatchJobs/Microsoft.Dynamics.DataEntities.SetBatchJobToWaiting"
BATCH_CANCEL_PATH = "/data/BatchJobs/Microsoft.Dynamics.DataEntities.SetBatchJobToCancelling"


def oauth_pre_cmd(adf_pre: dict) -> dict:
    pre_cmd = copy.deepcopy(adf_pre)
    pre_cmd["restName"] = "D365Auth"
    pre_cmd["restURLPath"] = "{{oauth_token_path}}"
    pre_cmd["restEndpoint"] = "{{oauth_token_url}}"
    pre_cmd["desc"] = "OAuth client credentials for D365 F&O (IFADF pattern; omit if CP uses OAuth 2.0 on AI 9.0.22+)"
    pre_cmd["name"] = "D365 Entra token"
    scope_body = (
        "grant_type=client_credentials&client_id={{application_id}}&"
        "client_secret={{client_secret}}&scope={{d365_environment_url}}/.default"
    )
    pre_cmd["body"] = scope_body
    pre_cmd["bodyBase64"] = base64.b64encode(scope_body.encode()).decode()
    for ei in pre_cmd.get("extractInfo", []) or []:
        for ds in ei.get("doSection", []) or []:
            ed = ds.get("extHandleData", {}).get("extractData", {})
            if ed.get("keepParamName"):
                ed["keepParamName"] = "D365_ACCESS_TOKEN"
    return pre_cmd


def rest_urls(dbx_rest: list) -> list:
    rest = copy.deepcopy(dbx_rest[:2])
    for ru in rest:
        ru["restName"] = (
            "D365Auth" if ru.get("restAuthentication", {}).get("authenticationTypeName") == "oauth2" else "D365OData"
        )
        ru["restURL"] = "{{d365_environment_url}}"
        ru["restEndpoint"] = "{{d365_environment_url}}"
        oauth = ru.get("restAuthentication", {}).get("oauthAuthentication")
        if oauth:
            oauth["oauth2APIAuthorizationEndpoint"] = "{{oauth_token_url}}"
            oauth["oauth2ClientId"] = "{{application_id}}"
            oauth["oauth2ClientSecret"] = "{{client_secret}}"
            oauth["oauth2tokenParamName"] = "D365_ACCESS_TOKEN"
            oauth["oauthBody"] = (
                "grant_type=client_credentials&client_id={{application_id}}&"
                "client_secret={{client_secret}}&scope={{d365_environment_url}}/.default"
            )
            oauth["oauthBodyCheck"] = True
    return rest


def bearer_cmd(cmd: dict) -> dict:
    cmd["restName"] = "D365OData"
    cmd["restEndpoint"] = "{{d365_environment_url}}"
    cmd["restURL"] = "{{d365_environment_url}}"
    cmd["restAuthentication"] = {
        "restEndpoint": "",
        "authStatus": "disabled",
        "authenticationTypeName": "none",
        "isPreemptive": False,
    }
    pairs = list(cmd.get("headersPairs") or [])
    pairs = [p for p in pairs if p.get("key") != "Authorization" and p.get("name") != "Authorization"]
    pairs.append({"key": "Authorization", "value": "Bearer {{D365_ACCESS_TOKEN}}"})
    pairs.append({"key": "Content-Type", "value": "application/json"})
    cmd["headersPairs"] = pairs
    cmd["headers"] = "Authorization=Bearer {{D365_ACCESS_TOKEN}};Content-Type=application/json"
    return cmd