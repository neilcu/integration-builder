#!/usr/bin/env python3
"""Build D365DMF.ctmai.template.json from IFA zips or SAPIENS baseline."""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO_ROOT))

from d365_fo_ai_common import bearer_cmd, oauth_pre_cmd, rest_urls
from toolkit.ifa_decode import DEFAULT_MEDIA, load_plugin

SAPIENS_BASELINE = REPO_ROOT / "integrations/sapiens/application-integrator/SAPIENS.ctmai.template.json"

DMF_BASE = "/data/DataManagementDefinitionGroups/Microsoft.Dynamics.DataEntities"
IMPORT_PATH = f"{DMF_BASE}.ImportFromPackageAsync"
EXPORT_PATH = f"{DMF_BASE}.ExportToPackage"
STATUS_PATH = f"{DMF_BASE}.GetExecutionSummaryStatus"
EXPORT_URL_PATH = f"{DMF_BASE}.GetExportedPackageUrl"


def build_template(adf: dict, aaf: dict, dbx: dict) -> dict:
    """Clone IFAAF + IFADF structure for D365 DMF OData (same approach as Sapiens builder)."""
    adf_pre = adf["app"]["executionTypes"][0]["ops"][0]["cmds"][0]
    aaf_submit = aaf["app"]["executionTypes"][0]["ops"][1]["cmds"][0]
    aaf_poll = aaf["app"]["executionTypes"][0]["ops"][1]["cmds"][2]

    pre_cmd = oauth_pre_cmd(adf_pre)

    import_cmd = bearer_cmd(copy.deepcopy(aaf_submit))
    import_cmd["httpMethod"] = "POST"
    import_cmd["name"] = "DMF ImportFromPackageAsync"
    import_cmd["desc"] = "Start DMF package import"
    import_cmd["restURLPath"] = IMPORT_PATH
    import_cmd["stepConditional"] = True
    import_cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionValue": "Import",
            "stepConditionOperator": "eq",
            "stepConditionParam": "Operation",
        }
    ]
    import_cmd["body"] = (
        '{"packageUrl":"{{package_url}}","definitionGroupId":"{{definition_group_id}}",'
        '"executionId":"{{execution_id}}","execute":{{execute_import}},'
        '"overwrite":{{overwrite}},"legalEntityId":"{{legal_entity_id}}"}'
    )
    import_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "d365-import-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "D365_EXECUTION_ID",
                            "keepParamInOutput": True,
                            "elementPath": "$.value",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]

    export_cmd = bearer_cmd(copy.deepcopy(aaf_submit))
    export_cmd["httpMethod"] = "POST"
    export_cmd["name"] = "DMF ExportToPackage"
    export_cmd["desc"] = "Start DMF package export"
    export_cmd["restURLPath"] = EXPORT_PATH
    export_cmd["stepConditional"] = True
    export_cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionValue": "Export",
            "stepConditionOperator": "eq",
            "stepConditionParam": "Operation",
        }
    ]
    export_cmd["body"] = (
        '{"definitionGroupId":"{{definition_group_id}}","packageName":"{{package_name}}",'
        '"executionId":"{{execution_id}}","reExecute":{{re_execute}},'
        '"legalEntityId":"{{legal_entity_id}}"}'
    )
    export_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "d365-export-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "D365_EXECUTION_ID",
                            "keepParamInOutput": True,
                            "elementPath": "$.value",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]

    poll_cmd = bearer_cmd(copy.deepcopy(aaf_poll))
    poll_cmd["httpMethod"] = "POST"
    poll_cmd["restURLPath"] = STATUS_PATH
    poll_cmd["name"] = "DMF poll execution status"
    poll_cmd["desc"] = "AAF verify-completion analog for GetExecutionSummaryStatus"
    poll_cmd["body"] = '{"executionId":"{{D365_EXECUTION_ID}}"}'
    poll_cmd["cmdType"] = "MonitorCompletion"
    poll_cmd["interval"] = "{{status_polling_frequency}}"
    poll_cmd["retryCount"] = "{{failure_tolerance}}"
    poll_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "d365-dmf-status-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "DMF_STATUS",
                            "keepParamInOutput": True,
                            "elementPath": "$.value",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]

    export_url_cmd = bearer_cmd(copy.deepcopy(aaf_submit))
    export_url_cmd["httpMethod"] = "POST"
    export_url_cmd["name"] = "DMF GetExportedPackageUrl"
    export_url_cmd["desc"] = "Optional post-export download URL (Operation=Export only)"
    export_url_cmd["restURLPath"] = EXPORT_URL_PATH
    export_url_cmd["stepConditional"] = True
    export_url_cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionValue": "1",
            "stepConditionOperator": "eq",
            "stepConditionParam": "fetch_export_package_url",
        },
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionValue": "Export",
            "stepConditionOperator": "eq",
            "stepConditionParam": "Operation",
        },
    ]
    export_url_cmd["body"] = '{"executionId":"{{D365_EXECUTION_ID}}"}'
    export_url_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "d365-export-url-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "DMF_EXPORT_PACKAGE_URL",
                            "keepParamInOutput": True,
                            "elementPath": "$.value",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]

    post_cmd = copy.deepcopy(adf["app"]["executionTypes"][0]["ops"][-1]["cmds"][0])
    post_cmd = bearer_cmd(post_cmd)
    post_cmd["httpMethod"] = "POST"
    post_cmd["restURLPath"] = STATUS_PATH
    post_cmd["body"] = '{"executionId":"{{D365_EXECUTION_ID}}"}'
    post_cmd["desc"] = "Post-execute status read (IFADF post pattern)"
    post_cmd["name"] = "Finalize DMF execution"

    app = {
        "name": "D365DMF12172026",
        "displayName": "D365 Finance DMF Package",
        "defaultType": "REST",
        "desc": "D365 F&O DMF import/export via OData. Structure from IFAAF (submit+poll) + IFADF (OAuth pre-exec).",
        "lastModified": "December 17, 2026",
        "version": "8.0.00.200",
        "deploymentVersion": 2,
        "wsdlURLs": [],
        "restURLs": rest_urls(dbx["app"]["restURLs"]),
        "simluationHost": "",
        "runtimeParams": [],
        "params": [],
        "executionTypes": [
            {
                "executionTypeName": "default",
                "ops": [
                    {"type": "pre-execute", "isEnabled": True, "cmds": [pre_cmd]},
                    {"type": "execute", "isEnabled": True, "cmds": [import_cmd, export_cmd]},
                    {"type": "execute", "isEnabled": True, "cmds": [poll_cmd]},
                    {"type": "post-execute", "isEnabled": True, "cmds": [post_cmd, export_url_cmd]},
                ],
            }
        ],
    }
    return {"app": app, "WSDLS": []}


def adapt_from_sapiens_baseline() -> dict:
    """Fallback when IFA media zips are unavailable: reuse cmd skeletons from SAPIENS template."""
    raw = json.loads(SAPIENS_BASELINE.read_text(encoding="utf-8"))
    ops = raw["app"]["executionTypes"][0]["ops"]
    adf = {"app": {"executionTypes": [{"ops": [{"cmds": [ops[0]["cmds"][0]]}, ops[3]]}]}}
    aaf = {
        "app": {
            "executionTypes": [
                {"ops": [{}, {"cmds": [ops[1]["cmds"][0], {}, ops[2]["cmds"][0]]}]}
            ]
        }
    }
    dbx = {"app": {"restURLs": raw["app"]["restURLs"]}}
    return build_template(adf, aaf, dbx)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--media", type=pathlib.Path, default=DEFAULT_MEDIA)
    parser.add_argument("-o", type=pathlib.Path, default=HERE / "D365DMF.ctmai.template.json")
    args = parser.parse_args()

    try:
        adf = load_plugin(args.media, "IFADF.1.0.08_f375", "ADF.ctmai")
        aaf = load_plugin(args.media, "IFAAF.1.0.06_c196", "AAF.ctmai")
        dbx = load_plugin(args.media, "IFDBX.1.0.10_DataBricks_14d7", "DBX.ctmai")
        payload = build_template(adf, aaf, dbx)
        source = "IFA media"
    except (FileNotFoundError, OSError):
        payload = adapt_from_sapiens_baseline()
        source = "SAPIENS baseline fallback"

    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(args.o, args.o.stat().st_size, source)


if __name__ == "__main__":
    main()