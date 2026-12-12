#!/usr/bin/env python3
"""Encode CTMEVENT.plugin.json → CTMEVENT.ctmai (microfocus-style JSON source of truth)."""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent

PLUGIN_JSON = HERE / "CTMEVENT.plugin.json"
OUT_CTMAI = HERE / "CTMEVENT.ctmai"
OUT_TEMPLATE = HERE / "CTMEVENT.ctmai.template.json"

EXPECTED_STEPS = {
    "Control-M session login",
    "Add global event (Automation API)",
    "Delete global event (Automation API)",
    "Control-M session logout",
}

CONNECTION_FIELDS = frozenset(
    {"ctm_em_api_base", "api_user", "api_password", "api_token", "auth_mode", "timeout"}
)
JOB_FIELDS = frozenset(
    {"CON_PRO", "global_prefix", "event_name", "event_date", "operation", "ctm_server"}
)

DISALLOWED = (
    "AirFlow",
    "DAG_",
    "/api/v1/dags",
    "Initiate DAG",
    "Reserved factory",
)


def to_ctmai(data: dict) -> bytes:
    payload = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return base64.encodebytes(gzip.compress(payload))


def validate(doc: dict) -> None:
    if set(doc.keys()) != {"app", "WSDLS"}:
        raise SystemExit(f"unexpected top-level keys: {doc.keys()}")
    app = doc["app"]
    if app.get("name") != "CTMEVENT12122026":
        raise SystemExit("app.name must be CTMEVENT12122026")
    blob = json.dumps(doc)
    for needle in DISALLOWED:
        if needle in blob:
            raise SystemExit(f"disallowed substring in plugin JSON: {needle!r}")

    et = app["executionTypes"][0]
    ops = et["ops"]
    if len(ops) != 4:
        raise SystemExit(f"expected 4 ops (pre, add, delete, post), got {len(ops)}")
    names = {c.get("name") for op in ops for c in op.get("cmds", [])}
    if names != EXPECTED_STEPS:
        raise SystemExit(f"unexpected step names: {sorted(names)}")

    groups: dict[str, set[str]] = {"con": set(), "form": set(), "output": set()}
    for p in et.get("params", []):
        g = p.get("group")
        if g in groups and p.get("name"):
            groups[g].add(p["name"])

    if not CONNECTION_FIELDS.issubset(groups["con"]):
        raise SystemExit(f"connection profile fields must be con group; missing {CONNECTION_FIELDS - groups['con']}")
    if not JOB_FIELDS.issubset(groups["form"]):
        raise SystemExit(f"job fields must be form group; missing {JOB_FIELDS - groups['form']}")
    for field in CONNECTION_FIELDS:
        if field in groups["form"]:
            raise SystemExit(f"{field} must not be in form group (belongs on connection profile)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build CTMEVENT.ctmai from CTMEVENT.plugin.json")
    parser.add_argument(
        "-i",
        type=pathlib.Path,
        default=PLUGIN_JSON,
        help="Source plugin JSON (edit this file, not IFA zips)",
    )
    parser.add_argument("-o", type=pathlib.Path, default=OUT_CTMAI, help="Output .ctmai path")
    parser.add_argument(
        "--template",
        type=pathlib.Path,
        default=OUT_TEMPLATE,
        help="Also write pretty JSON for review/diff",
    )
    args = parser.parse_args()

    doc = json.loads(args.i.read_text(encoding="utf-8"))
    validate(doc)
    args.template.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    args.o.write_bytes(to_ctmai(doc))
    print(f"plugin={args.i}")
    print(f"wrote {args.template} ({args.template.stat().st_size} bytes)")
    print(f"wrote {args.o} ({args.o.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())