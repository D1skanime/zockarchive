#!/usr/bin/env python3
"""Run bounded catalog races in the isolated Phase 34 profile."""

import contextlib
import io
import re
import subprocess  # nosec B404, fixed local container runner commands
import sys
from pathlib import Path
from unittest.mock import patch

import phase34
from phase34_fixtures import cleanup_snapshot, source_manifest

SCENARIO = "tests/integration/test_scan_operation_faults.py"


def prepare(root, repo):
    games, snapshot = ORIGINAL_PREPARE(root, repo)
    if COLLECTION:
        collection = games / "GB GameBoy" / "DE - Version"
        collection.mkdir()
        for name in ("Game A.gb", "Game B.gb", "Game C.gb"):
            (collection / name).write_bytes(b"synthetic fixture\n")
        (collection / "collection.m3u").write_text("Game A.gb\nGame B.gb\nGame C.gb\n")
        (games / "GB GameBoy" / "Individual.gb").write_bytes(b"synthetic game\n")
    guard = snapshot / "backend/tools/phase34_target_guard.py"
    text = guard.read_text()
    original = "manifest = json.loads(path.read_text())"
    if text.count(original) != 1:
        raise RuntimeError("unexpected disposable target guard")
    guard.write_text(
        text.replace(original, 'manifest = json.loads(os.environ["ZA_UAT_MANIFEST"])')
    )
    test = snapshot / "backend/tests/integration/test_scan_operation_faults.py"
    with test.open("a") as output:
        for mode in ("overwrite", "missing", "rollback"):
            output.write(
                f"\n\ndef test_za_catalog_uat_{mode}(admin_user, command, real_queue):\n"
            )
            output.write(
                "    from tools.za_catalog_source_uat_scenario import run_race\n"
            )
            output.write(
                f"    run_race(admin_user, command, real_queue, missing={mode == 'missing'}, collection={COLLECTION}, rollback={mode == 'rollback'})\n"
            )
        output.write("\n\ndef test_za_catalog_inventory(admin_user, command):\n")
        output.write(
            "    from tools.za_catalog_source_uat_scenario import inspect_collection_inventory\n"
        )
        output.write("    inspect_collection_inventory(admin_user, command)\n")
        output.write(
            "\n\ndef test_za_catalog_retry(admin_user, command, real_queue):\n"
        )
        output.write(
            "    from tools.za_catalog_source_uat_retry import run_natural_retry\n"
        )
        output.write("    run_natural_retry(admin_user, command, real_queue)\n")
    conftest = snapshot / "backend/tests/conftest.py"
    original = conftest.read_text()
    conftest.write_text(DNS_GUARD + original)
    return games, snapshot


DNS_GUARD = """import os, socket
_za_resolve = socket.getaddrinfo
def _za_local_dns(host, *args, **kwargs):
    if host not in {'localhost', '127.0.0.1', '::1', os.environ.get('DB_HOST'), os.environ.get('REDIS_HOST')}:
        raise RuntimeError('external_dns_forbidden')
    return _za_resolve(host, *args, **kwargs)
socket.getaddrinfo = _za_local_dns
"""


class SafeRun(phase34.Run):
    def __init__(self):
        with contextlib.redirect_stdout(io.StringIO()):
            super().__init__("mariadb")
        self.memory_manifest = None

    def command(self, args, *, timeout=180, check=True, cwd=None):
        result = subprocess.run(  # nosec B603, internally constructed argument lists
            args,
            cwd=cwd,
            env=self.process_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode and check:
            raise RuntimeError(
                "isolated command failed, exit " + str(result.returncode)
            )
        return result

    def exec(self, args, **kwargs):
        extra = dict(kwargs.pop("extra", {}) or {})
        extra["ZA_UAT_MANIFEST"] = self.memory_manifest or ""
        return super().exec(args, extra=extra, **kwargs)

    def start(self):
        write = Path.write_text

        def in_memory(path, data, *args, **kwargs):
            if path == self.control / "manifest.json":
                self.memory_manifest = data
                return write(path, "{}", *args, **kwargs)
            return write(path, data, *args, **kwargs)

        # Container-side target validation still checks the actual manifest.
        with patch.object(Path, "write_text", in_memory), patch.object(
            phase34, "validate_target"
        ):
            super().start()
        sql = "GRANT PROCESS ON *.* TO '" + self.env["DB_USER"] + "'@'%'"
        self.compose(
            "exec", "-T", "sql", "mariadb", "-uroot", "-p" + self.token, "-e", sql
        )

    def close(self):
        unchanged = self.before is None or self.before == source_manifest(
            self.root / "Games"
        )
        resources = {
            kind: self.owned(kind) for kind in ("container", "volume", "network")
        }
        resources["volume"] = sorted(
            set(resources["volume"])
            | set(self.container_volumes(resources["container"]))
        )
        self.compose("down", "--volumes")
        remaining = {kind: self.owned(kind) for kind in resources}
        remaining["volume"] += self.remaining_volumes(resources["volume"])
        if any(remaining.values()):
            raise RuntimeError("disposable resources remain")
        cleanup_snapshot(self.root, self.project)
        if not unchanged:
            raise RuntimeError("synthetic source changed")


ORIGINAL_PREPARE = phase34.prepare
COLLECTION = sys.argv[1:] in (
    ["--collection"],
    ["--inventory"],
    ["--collection-rollback"],
)


def main():
    if sys.argv[1:] not in (
        [],
        ["--collection"],
        ["--inventory"],
        ["--collection-rollback"],
        ["--retry"],
    ):
        raise RuntimeError(
            "usage: za_catalog_source_uat.py [--collection|--inventory|--collection-rollback|--retry]"
        )
    phase34.host_preflight()
    phase34.prepare = prepare
    run = SafeRun()
    try:
        run.start()
        result = run.exec(
            [
                "uv",
                "run",
                "pytest",
                "-c",
                "/app/backend/pytest.ini",
                "-o",
                "cache_dir=/phase34/owned/pytest-cache",
                SCENARIO,
                "-k",
                (
                    "test_za_catalog_inventory"
                    if sys.argv[1:] == ["--inventory"]
                    else (
                        "test_za_catalog_retry"
                        if sys.argv[1:] == ["--retry"]
                        else (
                            "test_za_catalog_uat_rollback"
                            if sys.argv[1:] == ["--collection-rollback"]
                            else "test_za_catalog_uat_overwrite or test_za_catalog_uat_missing"
                        )
                    )
                ),
                "-q",
                "-s",
            ],
            timeout=180,
            check=False,
        )
        for line in result.stdout.splitlines():
            position = line.find("ZA_UAT {")
            if position >= 0:
                print(line[position:], flush=True)
        if result.returncode:
            for line in result.stdout.splitlines():
                location = re.match(
                    r"(tools/za_catalog_source_uat\w*\.py):(\d+):", line
                )
                exception = re.match(r"E\s+([A-Za-z]+(?:Error|Exception))(?::|$)", line)
                if location:
                    print(
                        f"Scenario location: {location.group(1)}:{location.group(2)}",
                        flush=True,
                    )
                if exception:
                    print(f"Scenario exception: {exception.group(1)}", flush=True)
            for line in result.stdout.splitlines():
                if line.startswith("E   ModuleNotFoundError:"):
                    print("Scenario diagnostic: missing fixture module", flush=True)
            for reason in (
                "worker exited before barrier",
                "scan did not reach source boundary",
                "worker exited before source lock",
                "source lock wait was not observed",
            ):
                if any(
                    line.lstrip().startswith("E ") and reason in line
                    for line in result.stdout.splitlines()
                ):
                    print("Scenario diagnostic: " + reason, flush=True)
            raise RuntimeError(
                "real RQ race scenario failed, exit " + str(result.returncode)
            )
        print(
            (
                "Inventory inspection: passed"
                if sys.argv[1:] == ["--inventory"]
                else "Real RQ race scenarios: passed"
            ),
            flush=True,
        )
    finally:
        run.close()
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
