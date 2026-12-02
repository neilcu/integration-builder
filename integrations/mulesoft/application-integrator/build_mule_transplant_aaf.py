#!/usr/bin/env python3
"""Build MULE by minimal edit of IFAAF (keeps full 24-op layout + form metadata for import)."""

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


def _json_extract_block(aaf_block: dict, param_name: str, element_path: str) -> dict:
    block = copy.deepcopy(aaf_block)
    block["elementPath"] = element_path
    block["extractFrom"] = "BODY"
    block["responseContentType"] = "JSON"
    for ds in block.get("doSection", []) or []:
        ed = ds.get("extHandleData", {}).get("extractData", {})
        ed["keepParamName"] = param_name
        ed["keepParamInOutput"] = True
        ed["keepExtracted"] = True
    return block


def build_transplant(aaf: dict) -> dict:
    payload = copy.deepcopy(aaf)
    app = payload["app"]
    app["name"] = "MULE02122026"
    app["displayName"] = "MuleSoft Anypoint Flow"
    app["appGrpName"] = "MuleSoft"
    app["uuid"] = str(uuid.uuid4())
    app["desc"] = (
        "MuleSoft REST trigger + poll (transplanted from IFAAF for Application Integrator import). "
        "Tune {{mule_base_url}} and paths in the primary execute step."
    )
    app["lastModified"] = "December 2, 2026"

    ops = app["executionTypes"][0]["ops"]
    pre = ops[0]
    pre["isEnabled"] = False

    execute = ops[1]
    submit, kill, poll = execute["cmds"][0], execute["cmds"][1], execute["cmds"][2]

    submit["name"] = "Trigger Mule flow"
    submit["restEndpoint"] = "{{mule_base_url}}"
    submit["restURLPath"] = "{{mule_trigger_path}}"
    submit["httpMethod"] = "POST"
    submit["body"] = '{"source":"control-m","orderDate":"{{$ODATE}}"}'
    submit.pop("bodyBase64", None)
    if submit.get("extractInfo"):
        submit["extractInfo"] = [
            _json_extract_block(submit["extractInfo"][0], "MULE_CORRELATION_ID", "$.correlationId")
        ]

    kill["restEndpoint"] = "{{mule_base_url}}"
    kill["restURLPath"] = "{{mule_status_path}}/{{MULE_CORRELATION_ID}}"

    poll["name"] = "Verify Mule run completion"
    poll["restEndpoint"] = "{{mule_base_url}}"
    poll["restURLPath"] = "{{mule_status_path}}/{{MULE_CORRELATION_ID}}"
    if poll.get("extractInfo"):
        poll["extractInfo"] = [
            _json_extract_block(poll["extractInfo"][0], "MULE_RUN_STATUS", "$.status")
        ]

    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--media", type=pathlib.Path, default=DEFAULT_MEDIA)
    parser.add_argument("-o", type=pathlib.Path, default=HERE / "MULE.ctmai.template.json")
    args = parser.parse_args()
    aaf = load_plugin(args.media, "IFAAF.1.0.06_c196", "AAF.ctmai")
    payload = build_transplant(aaf)
    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ops = len(payload["app"]["executionTypes"][0]["ops"])
    print(args.o, args.o.stat().st_size, "ops", ops)


if __name__ == "__main__":
    main()