#!/usr/bin/env python3
"""Patch IFAHD baseline → CTMEVENT.plugin.json → CTMEVENT.ctmai."""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import pathlib
import re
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
    """Match integration-builder toolkit/build_ctmai.sh (no PEM newlines)."""
    payload = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(gzip.compress(payload))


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
    if et.get("opsCP") is None:
        raise SystemExit("executionTypes[0].opsCP must be present (IFAHD baseline)")
    ops = et["ops"]
    if len(ops) != 4:
        raise SystemExit(f"expected 4 ops, got {len(ops)}")
    names = {c.get("name") for op in ops for c in op.get("cmds", [])}
    if names != EXPECTED_STEPS:
        raise SystemExit(f"unexpected step names: {sorted(names)}")

    groups: dict[str, set[str]] = {"con": set(), "form": set(), "output": set()}
    for p in et.get("params", []):
        g = p.get("group")
        if g in groups and p.get("name"):
            groups[g].add(p["name"])

    if not CONNECTION_FIELDS.issubset(groups["con"]):
        raise SystemExit(f"missing con fields: {CONNECTION_FIELDS - groups['con']}")
    if not JOB_FIELDS.issubset(groups["form"]):
        raise SystemExit(f"missing form fields: {JOB_FIELDS - groups['form']}")
    for field in CONNECTION_FIELDS:
        if field in groups["form"]:
            raise SystemExit(f"{field} must be connection profile (con), not job form")

    param_names = {p["name"] for p in et.get("params", []) if p.get("name")}
    placeholders: set[str] = set(re.findall(r"\{\{([^}]+)\}\}", blob))
    for cmd in (c for op in ops for c in op.get("cmds", [])):
        b64 = cmd.get("bodyBase64") or ""
        if b64:
            try:
                decoded = base64.b64decode(b64).decode("utf-8")
            except Exception:
                continue
            placeholders.update(re.findall(r"\{\{([^}]+)\}\}", decoded))
    unknown = sorted(placeholders - param_names)
    if unknown:
        raise SystemExit(f"undefined attribute placeholders: {unknown}")


def main() -> int:
    sys.path.insert(0, str(HERE))
    from patch_ctmevent import patch, load_baseline

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--encode-only",
        action="store_true",
        help="Skip IFAHD patch; encode existing CTMEVENT.plugin.json",
    )
    parser.add_argument("-i", type=pathlib.Path, default=PLUGIN_JSON)
    parser.add_argument("-o", type=pathlib.Path, default=OUT_CTMAI)
    parser.add_argument("--template", type=pathlib.Path, default=OUT_TEMPLATE)
    args = parser.parse_args()

    if args.encode_only:
        doc = json.loads(args.i.read_text(encoding="utf-8"))
    else:
        doc = patch(load_baseline())
        args.i.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    validate(doc)
    args.template.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    args.o.write_bytes(to_ctmai(doc))
    b64 = args.o.read_bytes()
    if b"\n" in b64:
        raise SystemExit("ctmai must not contain PEM newlines")
    print(f"plugin={args.i}")
    print(f"wrote {args.o} ({args.o.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())