#!/usr/bin/env python3
"""Build CTMEVENT by minimal edit of IFAAF (full 24-op layout + factory metadata for AI import)."""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys
import uuid

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from toolkit.ifa_decode import load_plugin

from build_ctmevent_template_from_ifa import (
    add_event_cmd,
    delete_event_cmd,
    find_cmd,
    login_cmd,
    logout_cmd,
    pick_media,
)

HERE = pathlib.Path(__file__).resolve().parent


def _noop_poll(base: dict) -> dict:
    """Keep third execute slot shape; never runs (import layout matches IFAAF execute op)."""
    cmd = copy.deepcopy(base)
    cmd["stepConditional"] = True
    cmd["ConditionSteps"] = [
        {
            "stepConditionOption": "valueOfParam",
            "stepConditionParam": "operation",
            "stepConditionOperator": "eq",
            "stepConditionValue": "__ctmevent_poll_never__",
        }
    ]
    return cmd


def build_transplant(aaf: dict, params: list[dict], rest_urls: list[dict]) -> dict:
    payload = copy.deepcopy(aaf)
    app = payload["app"]
    app["name"] = "CTMEVENT12122026"
    app["displayName"] = "Control-M Publish Global Event"
    app["appGrpName"] = "Control-M"
    app["uuid"] = str(uuid.uuid4())
    app["desc"] = (
        "Hybrid migration bridge publisher: Automation API run/event add|delete for "
        "global conditions (PREFIX/EVENT_NAME). Transplanted from IFAAF for Application "
        "Integrator import. Pair with EM global prefix and Option A planning JSON."
    )
    app["lastModified"] = "December 12, 2026"
    app["params"] = copy.deepcopy(params)
    app["restURLs"] = copy.deepcopy(rest_urls)

    manual = find_cmd(aaf, "Manual JSON - V2")
    ops = app["executionTypes"][0]["ops"]

    pre = ops[0]
    pre["isEnabled"] = True
    pre["cmds"] = [login_cmd(manual)]

    execute = ops[1]
    submit, _kill, poll = execute["cmds"][0], execute["cmds"][1], execute["cmds"][2]
    execute["cmds"] = [
        add_event_cmd(manual),
        delete_event_cmd(manual),
        _noop_poll(poll),
    ]
    if submit.get("uid"):
        execute["cmds"][0]["uid"] = submit["uid"]

    post = ops[-1]
    post["isEnabled"] = True
    post["cmds"] = [logout_cmd(manual)]

    return payload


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

    # Reuse param/rest definitions from the surgical template builder.
    from build_ctmevent_template_from_ifa import build_template

    shell = build_template(aaf)
    params = shell["app"]["params"]
    rest_urls = shell["app"]["restURLs"]

    payload = build_transplant(aaf, params, rest_urls)
    args.o.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ops = len(payload["app"]["executionTypes"][0]["ops"])
    print(f"media={media}")
    print(args.o, args.o.stat().st_size, "ops", ops)


if __name__ == "__main__":
    main()