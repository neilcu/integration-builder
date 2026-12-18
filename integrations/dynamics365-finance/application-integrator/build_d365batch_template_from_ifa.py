#!/usr/bin/env python3
"""Build D365BATCH.ctmai.template.json from IFA zips or SAPIENS baseline."""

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

from d365_fo_ai_common import BATCH_CANCEL_PATH, BATCH_TRIGGER_PATH, bearer_cmd, oauth_pre_cmd, rest_urls
from toolkit.ifa_decode import DEFAULT_MEDIA, load_plugin

SAPIENS_BASELINE = REPO_ROOT / "integrations/sapiens/application-integrator/SAPIENS.ctmai.template.json"


def build_template(adf: dict, aaf: dict, dbx: dict) -> dict:
    adf_pre = adf["app"]["executionTypes"][0]["ops"][0]["cmds"][0]
    aaf_submit = aaf["app"]["executionTypes"][0]["ops"][1]["cmds"][0]
    aaf_poll = aaf["app"]["executionTypes"][0]["ops"][1]["cmds"][2]

    pre_cmd = oauth_pre_cmd(adf_pre)

    trigger_cmd = bearer_cmd(copy.deepcopy(aaf_submit))
    trigger_cmd["httpMethod"] = "POST"
    trigger_cmd["name"] = "SetBatchJobToWaiting"
    trigger_cmd["desc"] = "Requeue D365 batch job (journal posting, revaluation, etc.)"
    trigger_cmd["restURLPath"] = BATCH_TRIGGER_PATH
    trigger_cmd["handleRc"] = True
    trigger_cmd["body"] = '{"batchJobId":{{batch_job_id}}}'
    trigger_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "d365-batch-queue-success",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "BATCH_QUEUE_SUCCESS",
                            "keepParamInOutput": True,
                            "elementPath": "$.IsSuccess",
                            "value": "",
                        }
                    },
                },
                {
                    "uid": "d365-batch-queue-message",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "BATCH_QUEUE_MESSAGE",
                            "keepParamInOutput": True,
                            "elementPath": "$.reponseMessage",
                            "value": "",
                        }
                    },
                },
            ]
        }
    ]

    poll_cmd = bearer_cmd(copy.deepcopy(aaf_poll))
    poll_cmd["httpMethod"] = "GET"
    poll_cmd["restURLPath"] = "/data/BatchJobs({{batch_job_id}})"
    poll_cmd["name"] = "Poll BatchJobs status"
    poll_cmd["desc"] = "Poll until Ended (OK) or Error/Canceled (not OK)"
    poll_cmd["body"] = ""
    poll_cmd["cmdType"] = "MonitorCompletion"
    poll_cmd["interval"] = "{{status_polling_frequency}}"
    poll_cmd["retryCount"] = "{{failure_tolerance}}"
    poll_cmd["extractInfo"] = [
        {
            "doSection": [
                {
                    "uid": "d365-batch-status-extract",
                    "extHandleData": {
                        "extractData": {
                            "keepParamName": "BATCH_STATUS",
                            "keepParamInOutput": True,
                            "elementPath": "$.Status",
                            "value": "",
                        }
                    },
                }
            ]
        }
    ]

    post_cmd = copy.deepcopy(adf["app"]["executionTypes"][0]["ops"][-1]["cmds"][0])
    post_cmd = bearer_cmd(post_cmd)
    post_cmd["httpMethod"] = "GET"
    post_cmd["restURLPath"] = "/data/BatchJobs({{batch_job_id}})"
    post_cmd["body"] = ""
    post_cmd["desc"] = "Post-execute batch status read"
    post_cmd["name"] = "Finalize batch job"

    abort_cmd = bearer_cmd(copy.deepcopy(aaf_submit))
    abort_cmd["httpMethod"] = "POST"
    abort_cmd["name"] = "SetBatchJobToCancelling"
    abort_cmd["desc"] = "Manual abort (optional AI on-job kill mapping)"
    abort_cmd["restURLPath"] = BATCH_CANCEL_PATH
    abort_cmd["body"] = '{"batchJobId":{{batch_job_id}}}'
    abort_cmd["stepConditional"] = True
    abort_cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionValue": "1",
            "stepConditionOperator": "eq",
            "stepConditionParam": "enable_manual_abort",
        }
    ]

    app = {
        "name": "D365BATCH12182026",
        "displayName": "D365 Finance Batch Job",
        "defaultType": "REST",
        "desc": "D365 F&O SysAdmin batch jobs via Batch OData (SetBatchJobToWaiting + BatchJobs poll).",
        "lastModified": "December 18, 2026",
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
                    {"type": "execute", "isEnabled": True, "cmds": [trigger_cmd]},
                    {"type": "execute", "isEnabled": True, "cmds": [poll_cmd]},
                    {"type": "post-execute", "isEnabled": True, "cmds": [post_cmd, abort_cmd]},
                ],
            }
        ],
    }
    return {"app": app, "WSDLS": []}


def adapt_from_sapiens_baseline() -> dict:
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
    parser.add_argument("-o", type=pathlib.Path, default=HERE / "D365BATCH.ctmai.template.json")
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