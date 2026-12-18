"""CLI for Control-M command-job smoke tests."""

from __future__ import annotations

import argparse
import json
import sys

from d365dmf_ctm.client import D365DmfClient
from d365dmf_ctm.exit_codes import CtmExitCode


def _echo(key: str, value: str) -> None:
    print(f"{key}={value}")


def _terminal_rc(status: str) -> int:
    st = status.strip()
    if st == "Succeeded":
        return int(CtmExitCode.OK)
    if st in ("Failed", "Canceled", "PartiallySucceeded"):
        return int(CtmExitCode.ERROR)
    if st in ("Executing", "NotRun", "Unknown"):
        return int(CtmExitCode.SOFT_FAIL)
    return int(CtmExitCode.SOFT_FAIL)


def cmd_run(args: argparse.Namespace) -> int:
    client = D365DmfClient()
    scenario = args.scenario
  # import-ok -> operation import
    if scenario.startswith("import"):
        result = client.start_import(scenario=scenario)
        op = "Import"
    elif scenario.startswith("export"):
        result = client.start_export(scenario=scenario)
        op = "Export"
    else:
        _echo("REASON", "unknown_scenario")
        return int(CtmExitCode.USAGE)

    execution_id = str(result.get("executionId") or result.get("value") or "")
    _echo("OPERATION", op)
    _echo("SCENARIO", scenario)
    _echo("EXECUTION_ID", execution_id)

    polled = client.poll_until_terminal(execution_id)
    status = str(polled.get("status", "Unknown"))
    _echo("DMF_STATUS", status)
    return _terminal_rc(status)


def cmd_status(args: argparse.Namespace) -> int:
    if not args.execution_id:
        _echo("STATUS", "UNKNOWN")
        return int(CtmExitCode.USAGE)
    client = D365DmfClient()
    result = client.get_execution_status(args.execution_id)
    status = str(result.get("value", "Unknown"))
    _echo("DMF_STATUS", status)
    _echo("EXECUTION_ID", args.execution_id)
    return _terminal_rc(status)


def cmd_batch(args: argparse.Namespace) -> int:
    client = D365DmfClient()
    scenario = args.scenario
    batch_job_id = args.batch_job_id or "5637144576"
    queued = client.queue_batch_job(batch_job_id=batch_job_id, scenario=scenario)
    _echo("BATCH_JOB_ID", batch_job_id)
    _echo("SCENARIO", scenario)
    _echo("QUEUE_SUCCESS", str(queued.get("IsSuccess", "")))
    status = str(client.get_batch_status(batch_job_id).get("Status", "Unknown"))
    _echo("BATCH_STATUS", status)
    if status == "Ended":
        return int(CtmExitCode.OK)
    if status in ("Error", "Canceled"):
        return int(CtmExitCode.ERROR)
    return int(CtmExitCode.SOFT_FAIL)


def cmd_poll(args: argparse.Namespace) -> int:
    client = D365DmfClient()
    result = client.poll_until_terminal(args.execution_id, max_attempts=args.attempts)
    print(json.dumps(result, indent=2))
    return _terminal_rc(str(result.get("status", "")))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="d365dmf-ctm")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Submit mock DMF import/export for a named scenario")
    p_run.add_argument("--scenario", required=True)
    p_run.set_defaults(func=cmd_run)

    p_status = sub.add_parser("status", help="Get mock execution summary status")
    p_status.add_argument("execution_id", nargs="?")
    p_status.set_defaults(func=cmd_status)

    p_batch = sub.add_parser("batch", help="Mock batch queue + status (D365BATCH parity)")
    p_batch.add_argument("--scenario", required=True)
    p_batch.add_argument("--batch-job-id")
    p_batch.set_defaults(func=cmd_batch)

    p_poll = sub.add_parser("poll", help="Poll until terminal DMF status")
    p_poll.add_argument("execution_id")
    p_poll.add_argument("--attempts", type=int, default=10)
    p_poll.set_defaults(func=cmd_poll)

    args = parser.parse_args(argv)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()