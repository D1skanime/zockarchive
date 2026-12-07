#!/usr/bin/env python3
"""Fail-closed, disposable exact-image lifecycle runner for Phase 63.

It has no production targets, provider configuration, browser tooling, or test
execution. Every command runs only in its generated, internal Compose project.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess  # nosec B404, all Docker argv are explicit lists
import tempfile
import uuid
from pathlib import Path

import phase34
from phase34_cleanup import container_volumes, owned, remaining_volumes
from phase34_fixtures import redact_output
from phase34_target_guard import expected_environment, validate_target
from phase63_lifecycle_receipt import (
    ALLOWED_IMAGES,
    FixtureObservation,
    ImageObservation,
    LifecycleReceipt,
    ResourceIdentity,
    StateComparison,
    fixture_digest,
)

COMPOSE = Path(__file__).with_name("phase63_lifecycle.compose.yml")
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
PREDECESSOR = re.compile(
    r"ghcr\.io/d1skanime/zockarchive:0\.1\.0-beta\.(?:[0-9]|1[0-9]|2[0-4])(?:-slim)?$"
)


def _exact_image(value: str) -> str:
    if value not in ALLOWED_IMAGES:
        raise RuntimeError("only exact Beta25 full or slim image tags are allowed")
    return value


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


def _string_mapping(value: object, name: str) -> dict[str, str]:
    """Require a JSON object whose keys and values are strings."""

    if not isinstance(value, dict):
        raise RuntimeError(name + " must be a string mapping")
    mapping = {
        key: entry
        for key, entry in value.items()
        if isinstance(key, str) and isinstance(entry, str)
    }
    if len(mapping) != len(value):
        raise RuntimeError(name + " must be a string mapping")
    return mapping


def _object_mapping(value: object, name: str) -> dict[str, object]:
    """Require a JSON object with string keys before reading its values."""

    if not isinstance(value, dict):
        raise RuntimeError(name + " must be an object")
    mapping = {key: entry for key, entry in value.items() if isinstance(key, str)}
    if len(mapping) != len(value):
        raise RuntimeError(name + " must be an object")
    return mapping


class LifecycleRun:
    """Own one labelled temporary project and preserve redacted command evidence."""

    def __init__(self, image: str, fixture: Path, receipt_path: Path):
        self.image = _exact_image(image)
        self.fixture_input = fixture.resolve()
        self.receipt_path = receipt_path.resolve()
        self.token = uuid.uuid4().hex
        self.project = "pgdp34-" + self.token
        self.root = Path(tempfile.mkdtemp(prefix=self.project + "-"))
        self.evidence = self.root / "evidence"
        self.fixture = self.root / "fixture" / self.fixture_input.name
        self.evidence.mkdir()
        self.fixture.parent.mkdir()
        self.env = expected_environment(self.token, "mariadb")
        self.env.update(
            {
                "P63_SQL_IMAGE": "mariadb:10.11",
                "P63_REDIS_IMAGE": "redis:7-alpine",
                "P63_APP_IMAGE": self.image,
                "P63_FIXTURE": str(self.fixture),
            }
        )
        self.records: list[dict[str, object]] = []
        self.counter = 0
        self.manifest: dict[str, object] | None = None
        self.cleanup_armed = False

    def preflight(self) -> None:
        phase34.host_preflight()
        if not self.fixture_input.is_file() or self.fixture_input.is_symlink():
            raise RuntimeError("fixture must be a regular local file")
        if self.fixture_input.stat().st_size > 1024 * 1024:
            raise RuntimeError("fixture exceeds the harmless one-megabyte limit")
        if self.receipt_path == self.root or self.root in self.receipt_path.parents:
            raise RuntimeError("receipt must survive temporary harness cleanup")
        if COMPOSE.resolve().parent != phase34.REPO / "backend" / "tools":
            raise RuntimeError("unexpected lifecycle Compose location")

    def process_env(self) -> dict[str, str]:
        inherited = {
            key: os.environ[key]
            for key in (
                "PATH",
                "HOME",
                "DOCKER_HOST",
                "DOCKER_CONTEXT",
                "DOCKER_CONFIG",
                "XDG_RUNTIME_DIR",
            )
            if key in os.environ
        }
        return {**inherited, **self.env}

    def command(self, args: list[str], *, check: bool = True, timeout: int = 300):
        self.counter += 1
        result = subprocess.run(  # nosec B603, explicit controlled Docker argv
            args,
            env=self.process_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        log = f"{self.counter:02}.log"
        self.evidence.joinpath(log).write_text(
            redact_output(result.stdout + result.stderr, self.token), encoding="utf-8"
        )
        self.records.append(
            {
                "command": [item.replace(self.token, "<run-token>") for item in args],
                "exit": result.returncode,
                "log": log,
            }
        )
        self.evidence.joinpath("commands.json").write_text(
            json.dumps(self.records, indent=2), encoding="utf-8"
        )
        if check and result.returncode:
            raise RuntimeError("command failed, see isolated evidence " + log)
        return result

    def compose(self, *args: str, check: bool = True, timeout: int = 300):
        return self.command(
            [
                "docker",
                "compose",
                "--env-file",
                "/dev/null",
                "-p",
                self.project,
                "-f",
                str(COMPOSE),
                *args,
            ],
            check=check,
            timeout=timeout,
        )

    def inspect(self, kind: str, identity: str) -> dict[str, object]:
        return json.loads(self.command(["docker", kind, "inspect", identity]).stdout)[0]

    def resolve_image(self, image: str, *, pull: bool) -> ImageObservation | None:
        if pull:
            self.command(["docker", "pull", image], timeout=600)
        digests = self.command(
            ["docker", "image", "inspect", "--format", "{{json .RepoDigests}}", image],
            check=False,
        )
        architecture = self.command(
            ["docker", "image", "inspect", "--format", "{{.Architecture}}", image],
            check=False,
        )
        if digests.returncode or architecture.returncode:
            return None
        try:
            repository, separator, _ = image.rpartition(":")
            if not separator:
                return None
            observed = next(
                value.rsplit("@", 1)[1]
                for value in json.loads(digests.stdout)
                if value.startswith(repository + "@")
            )
        except (StopIteration, ValueError, TypeError, IndexError):
            return None
        return ImageObservation(
            tag=image, digest=observed, architecture=architecture.stdout.strip()
        )

    def discover_predecessor(self, source: str | None) -> ImageObservation | None:
        if source is None:
            return None
        if not PREDECESSOR.fullmatch(source):
            raise RuntimeError(
                "upgrade source must be an exact immutable Beta predecessor"
            )
        if source.endswith("-slim") != self.image.endswith("-slim"):
            raise RuntimeError("upgrade source must match the target image variant")
        return self.resolve_image(source, pull=False)

    def prepare_fixture(self) -> FixtureObservation:
        shutil.copyfile(self.fixture_input, self.fixture)
        self.fixture.chmod(0o444)
        return FixtureObservation(
            name=self.fixture.name, sha256=fixture_digest(str(self.fixture))
        )

    def start(self) -> ResourceIdentity:
        self.compose("config", "--quiet")
        self.cleanup_armed = True
        self.compose("up", "-d", "--pull", "never", timeout=300)
        sql = self.compose("ps", "-q", "sql").stdout.strip()
        redis = self.compose("ps", "-q", "redis").stdout.strip()
        if not sql or not redis:
            raise RuntimeError("isolated SQL and Redis services did not start")
        network = self.inspect("network", self.project + "_isolated")
        manifest: dict[str, object] = {
            "token": self.token,
            "project": self.project,
            "environment": expected_environment(self.token, "mariadb"),
            "network": {
                "name": network["Name"],
                "id": network["Id"],
                "internal": network["Internal"],
                "labels": network["Labels"],
            },
        }
        for service, identity in (("sql", sql), ("redis", redis)):
            item = self.inspect("container", identity)
            config = _object_mapping(item.get("Config"), "container Config")
            labels = _string_mapping(config.get("Labels"), "container labels")
            network_settings = _object_mapping(
                item.get("NetworkSettings"), "container NetworkSettings"
            )
            networks = _object_mapping(
                network_settings.get("Networks"), "container Networks"
            )
            network_ids = []
            for entry in networks.values():
                network_entry = _object_mapping(entry, "container network entry")
                network_id = network_entry.get("NetworkID")
                if not isinstance(network_id, str):
                    raise RuntimeError("container network entry lacks NetworkID")
                network_ids.append(network_id)
            manifest[service] = {
                "id": item["Id"],
                "labels": labels,
                "networks": network_ids,
            }
        info = self.command(
            [
                "docker",
                "exec",
                "-e",
                "REDISCLI_AUTH=" + self.token,
                redis,
                "redis-cli",
                "INFO",
                "server",
            ]
        ).stdout
        manifest["redis_run_id"] = dict(
            line.split(":", 1) for line in info.splitlines() if ":" in line
        )["run_id"]
        manifest_path = self.root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        validate_target(
            {**self.env, "PHASE34_MANIFEST": str(manifest_path)}, verify_redis=False
        )
        self.manifest = manifest
        volumes = sorted(set(container_volumes(self, owned(self, "container"))))
        return ResourceIdentity(
            self.project, self.project + "_isolated", tuple(volumes)
        )

    def stage(self, name: str, argv: list[str]) -> dict[str, object]:
        if self.manifest is None:
            raise RuntimeError("unverified lifecycle target")
        app = self.compose("ps", "-q", "app").stdout.strip()
        if not app:
            raise RuntimeError("isolated app service is unavailable")
        result = self.command(["docker", "exec", app, *argv], check=False)
        return {"exit": result.returncode, "log": self.records[-1]["log"]}

    def upgrade(self, target: ImageObservation) -> None:
        self.env["P63_APP_IMAGE"] = target.immutable_reference
        self.compose("up", "-d", "--no-deps", "--force-recreate", "app", timeout=300)

    def state(self, argv: list[str]) -> dict[str, str]:
        observation = self.stage("login", argv)
        if observation["exit"] != 0:
            raise RuntimeError("state observation command failed")
        log = self.evidence / str(observation["log"])
        try:
            payload = json.loads(log.read_text(encoding="utf-8"))
        except ValueError as error:
            raise RuntimeError("state observation did not return JSON") from error
        if (
            not isinstance(payload, dict)
            or set(payload)
            != {
                "catalog",
                "media",
                "identifiers",
                "settings",
                "selections",
            }
            or not all(isinstance(value, str) and value for value in payload.values())
        ):
            raise RuntimeError("state observation lacks preservation manifest")
        return payload

    def close(self) -> None:
        if not self.cleanup_armed:
            shutil.rmtree(self.root, ignore_errors=True)
            return
        resources = {
            kind: owned(self, kind) for kind in ("container", "volume", "network")
        }
        resources["volume"] = sorted(
            set(resources["volume"])
            | set(container_volumes(self, resources["container"]))
        )
        self.compose("down", "--volumes")
        remaining = {kind: owned(self, kind) for kind in resources}
        remaining["volume"] = sorted(
            set(remaining["volume"]) | set(remaining_volumes(self, resources["volume"]))
        )
        if any(remaining.values()):
            raise RuntimeError(
                "owned-only cleanup did not remove every lifecycle resource"
            )
        shutil.rmtree(self.root)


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
