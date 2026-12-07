#!/usr/bin/env python3
"""Fail-closed, disposable exact-image lifecycle runner for Phase 63.

It has no production targets, provider configuration, browser tooling, or test
execution. Every command runs only in its generated, internal Compose project.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess  # nosec B404, all Docker argv are explicit lists
from pathlib import Path

from phase63_lifecycle_receipt import (
    ALLOWED_IMAGES,
    LifecycleReceipt,
    StateComparison,
)
from phase63_lifecycle_run import LifecycleRun

STAGES = (
    "setup",
    "login",
    "library",
    "small_download",
    "upgrade",
    "backup",
    "restore",
    "restart_login",
)
PRE_UPGRADE = STAGES[:4]


def _command_spec(values: list[str]) -> dict[str, list[str]]:
    commands: dict[str, list[str]] = {}
    for value in values:
        stage, separator, command = value.partition("=")
        if not separator or stage not in STAGES or not command.strip():
            raise RuntimeError("stage commands use STAGE=explicit argv")
        if stage in commands:
            raise RuntimeError("stage command supplied more than once: " + stage)
        commands[stage] = shlex.split(command)
    return commands


def _state_spec(values: list[str]) -> dict[str, list[str]]:
    commands: dict[str, list[str]] = {}
    for value in values:
        name, separator, command = value.partition("=")
        if not separator or name not in {"before", "after"} or not command.strip():
            raise RuntimeError("state commands use before=ARGV or after=ARGV")
        commands[name] = shlex.split(command)
    return commands


def execute(args: argparse.Namespace) -> int:
    commands = _command_spec(args.stage_command)
    states = _state_spec(args.state_command)
    run = LifecycleRun(args.image, Path(args.fixture), Path(args.receipt))
    receipt: LifecycleReceipt | None = None
    lifecycle_error: BaseException | None = None
    try:
        run.preflight()
        target = run.resolve_image(run.image, pull=True)
        if target is None:
            raise RuntimeError("target image is not observable after exact-tag pull")
        target.validate(target=True)
        source = run.discover_predecessor(args.upgrade_source)
        fixture = run.prepare_fixture()
        if source is not None:
            source.validate()
            run.env["P63_APP_IMAGE"] = source.immutable_reference
        else:
            run.env["P63_APP_IMAGE"] = target.immutable_reference
        resources = run.start()
        receipt = LifecycleReceipt(
            target=target, fixture=fixture, resources=resources, upgrade_source=source
        )
        for stage in PRE_UPGRADE:
            if stage not in commands:
                receipt.limit(stage + " observation unavailable")
                continue
            receipt.record(stage, run.stage(stage, commands[stage]))
        if source is None:
            receipt.limit("upgrade not run: immutable predecessor unavailable")
        else:
            if "before" not in states:
                receipt.limit("before preservation manifest unavailable")
            before = run.state(states["before"]) if "before" in states else None
            run.upgrade(target)
            for stage in STAGES[4:]:
                if stage not in commands:
                    receipt.limit(stage + " observation unavailable")
                    continue
                receipt.record(stage, run.stage(stage, commands[stage]))
            after = run.state(states["after"]) if "after" in states else None
            if before is not None and after is not None:
                receipt.comparison = StateComparison(before=before, after=after)
            else:
                receipt.limit("after preservation manifest unavailable")
    except BaseException as error:
        lifecycle_error = error

    receipt_error: BaseException | None = None
    cleanup_error: BaseException | None = None
    receipt_written = False
    if receipt is not None:
        try:
            receipt.write(str(run.receipt_path), run_token=run.token)
            receipt_written = True
        except BaseException as error:
            receipt_error = error
    try:
        run.close()
    except BaseException as error:
        cleanup_error = error
        if receipt is not None and receipt_written:
            receipt.limit("cleanup incomplete: " + type(error).__name__)
            try:
                receipt.write(str(run.receipt_path), run_token=run.token)
            except BaseException as write_error:
                if receipt_error is None:
                    receipt_error = write_error

    if lifecycle_error is not None:
        raise lifecycle_error.with_traceback(lifecycle_error.__traceback__)
    if receipt_error is not None:
        raise receipt_error.with_traceback(receipt_error.__traceback__)
    if cleanup_error is not None:
        raise cleanup_error.with_traceback(cleanup_error.__traceback__)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, choices=sorted(ALLOWED_IMAGES))
    parser.add_argument("--fixture", required=True)
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--upgrade-source")
    parser.add_argument("--stage-command", action="append", default=[])
    parser.add_argument("--state-command", action="append", default=[])
    return execute(parser.parse_args())


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        print("BLOCKED:", error)
        raise SystemExit(1) from error
