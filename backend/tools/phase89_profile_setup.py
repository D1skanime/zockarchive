"""Validate the isolated inputs that permit a Phase 89 profile run.

The profiler imports application modules only after this module has rejected
configured services, unreviewed fixtures, or source checkouts outside the
explicit disposable harness.
"""

from __future__ import annotations

import json
import os
import re
import subprocess  # nosec B404 - validates only the requested local Git checkout
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ISOLATION_MARKER = "phase89-isolated-service-profile"
CONFIGURATION_ENVIRONMENT = (
    "DATABASE_URL",
    "SQLALCHEMY_DATABASE_URI",
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWD",
    "DB_QUERY_JSON",
    "ROMM_DB_DRIVER",
    "REDIS_URL",
    "REDIS_HOST",
    "REDIS_PORT",
    "REDIS_PASSWORD",
    "REDIS_USERNAME",
    "REDIS_DB",
    "REDIS_SSL",
)


@dataclass(frozen=True)
class HarnessConfiguration:
    """Resolved ephemeral targets after all target-boundary checks succeed."""

    database: dict[str, Any]
    cache: dict[str, Any]
    application: dict[str, Any]
    harness_id: str


@dataclass(frozen=True)
class SourceCheckout:
    """A revision-checked resolver tree imported by this supplied profiler."""

    root: Path
    revision: str


def refuse(reason: str) -> None:
    """Reject an input before it can select a configured application service."""
    raise ValueError(f"Phase89 isolated profile refused: {reason}")


def load_source_checkout(path: Path, requested_revision: str) -> SourceCheckout:
    """Resolve a detached source tree before its application modules are importable."""
    root = path.resolve()
    if not (root / "backend" / "handler").is_dir():
        refuse("--source-checkout must contain backend/handler")
    isolated_revision = os.environ.get("PHASE89_ISOLATED_SOURCE_REVISION")
    if (
        os.environ.get("PHASE89_ISOLATION_MARKER") == ISOLATION_MARKER
        and isolated_revision == requested_revision
    ):
        return SourceCheckout(root=root, revision=requested_revision)
    try:
        resolved = (
            subprocess.run(  # nosec B603 B607 - fixed executable and argument list
                [
                    "git",
                    "-C",
                    str(root),
                    "rev-parse",
                    "--verify",
                    f"{requested_revision}^{{commit}}",
                ],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        )
        checked_out = (
            subprocess.run(  # nosec B603 B607 - fixed executable and argument list
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("source checkout revision cannot be validated") from exc
    if resolved != checked_out:
        refuse("--source-checkout HEAD does not match --source-revision")
    return SourceCheckout(root=root, revision=resolved)


def import_source_modules(source: SourceCheckout) -> None:
    """Import only the validated resolver tree, never the profiler's branch tree."""
    profiler_backend = str(Path(__file__).resolve().parent.parent)
    if profiler_backend not in sys.path:
        sys.path.insert(0, profiler_backend)
    # Load the profiler's lazy database decorator before selecting the historical
    # source tree. Older revisions import it while handler.database is partial.
    import decorators.database  # noqa: F401

    source_backend = str(source.root / "backend")
    for name in tuple(sys.modules):
        if name in {"handler", "config"} or name.startswith(("handler.", "config.")):
            del sys.modules[name]
    sys.path.insert(0, source_backend)


def disposable_output_directory(raw: str) -> Path:
    """Keep reports below an explicitly supplied disposable TMPDIR root."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        refuse("TMPDIR must name a disposable output root")
    assert isinstance(tmpdir, str)
    root = Path(tmpdir).resolve()
    destination = Path(raw).resolve()
    if not root.is_dir() or (destination != root and root not in destination.parents):
        refuse("--output-dir must be below an existing TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def load_fixture(path: Path) -> dict[str, Any]:
    """Accept only the reviewed two-scale fixture and bounded report contract."""
    try:
        fixture = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("fixture is unreadable JSON") from exc
    required = {
        "profile_version",
        "fixture_kind",
        "provider_mode",
        "scales",
        "limits",
        "required_report_fields",
        "isolation",
    }
    if not isinstance(fixture, dict) or not required <= fixture.keys():
        refuse("fixture lacks required profile fields")
    if (
        fixture["profile_version"] != 1
        or fixture["provider_mode"] != "frozen_local_only"
    ):
        refuse("fixture version or provider mode is not approved")
    if set(fixture["scales"]) != {"smoke", "100k", "500k"}:
        refuse("fixture must define smoke, 100k and 500k profiles")
    required_scale = {
        "game_count",
        "localized_description_count",
        "active_confirmations",
        "retractions",
        "contradictory_evidence",
        "community_generations",
        "history_events",
        "long_history_events_per_context",
        "token_fan_out",
        "concurrent_scan_workers",
        "scan_decisions_per_worker",
        "repository_probe_samples",
        "repository_probe_parallelism",
    }
    for name, scale in fixture["scales"].items():
        if not isinstance(scale, dict) or not required_scale <= scale.keys():
            refuse(f"{name} profile is incomplete")
        if any(
            not isinstance(scale[key], int) or scale[key] <= 0 for key in required_scale
        ):
            refuse(f"{name} profile has an invalid bounded value")
    limits = fixture["limits"]
    if not isinstance(limits, dict) or any(
        not isinstance(value, int) or value <= 0 for value in limits.values()
    ):
        refuse("fixture limits must be positive integers")
    required_report_fields = fixture["required_report_fields"]
    if not (
        isinstance(required_report_fields, list)
        and required_report_fields
        and all(
            isinstance(field, str)
            and field
            and all(part.isidentifier() for part in field.split("."))
            for field in required_report_fields
        )
    ):
        refuse("fixture report contract is invalid")
    isolation = fixture["isolation"]
    if (
        not isinstance(isolation, dict)
        or isolation.get("required_marker") != ISOLATION_MARKER
        or not isinstance(isolation.get("schema_prefix"), str)
        or not isinstance(isolation.get("cache_namespace_prefix"), str)
    ):
        refuse("fixture isolation contract is invalid")
    return fixture


def load_harness(path: Path, fixture: dict[str, Any]) -> HarnessConfiguration:
    """Verify explicit ephemeral targets without recording credentials in reports."""
    if any(os.environ.get(name) for name in CONFIGURATION_ENVIRONMENT):
        refuse("inherited database or cache configuration is not allowed")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("service configuration is unreadable JSON") from exc
    if not isinstance(raw, dict) or raw.get("isolation_marker") != ISOLATION_MARKER:
        refuse("missing explicit isolated-service marker")
    if raw.get("frozen_local_provider") is not True:
        refuse("frozen local provider seam is not confirmed")
    harness_id = raw.get("harness_id")
    database, cache, application = (
        raw.get("database"),
        raw.get("cache"),
        raw.get("application"),
    )
    if not isinstance(harness_id, str) or not re.fullmatch(
        r"[a-f0-9]{16,64}", harness_id
    ):
        refuse("harness_id must be a hexadecimal ephemeral identity")
    if not all(isinstance(value, dict) for value in (database, cache, application)):
        refuse("database, cache and application configuration are required")
    required_database = {"driver", "host", "port", "name", "user", "password_env"}
    required_cache = {"host", "port", "database", "namespace", "password_env"}
    if (
        not required_database <= database.keys()
        or not required_cache <= cache.keys()
        or not {"auth_secret_env"} <= application.keys()
    ):
        refuse("service configuration is incomplete")
    if database["driver"] not in {"mariadb", "mysql"}:
        refuse("only an isolated MariaDB/MySQL harness is supported")
    if not isinstance(database["port"], int) or not 1 <= database["port"] <= 65535:
        refuse("database port is invalid")
    if not isinstance(cache["port"], int) or not 1 <= cache["port"] <= 65535:
        refuse("cache port is invalid")
    if not isinstance(cache["database"], int) or not 0 <= cache["database"] <= 15:
        refuse("cache database index is invalid")
    isolation = fixture["isolation"]
    if not database["name"].startswith(isolation["schema_prefix"]):
        refuse("database schema does not use the disposable prefix")
    if not cache["namespace"].startswith(isolation["cache_namespace_prefix"]):
        refuse("cache namespace does not use the disposable prefix")
    expected_hosts = (f"sql-phase89-{harness_id}", f"cache-phase89-{harness_id}")
    if database["host"] != expected_hosts[0] or cache["host"] != expected_hosts[1]:
        refuse("service host does not bind to the declared ephemeral harness")
    for service in (database, cache):
        password_env = service["password_env"]
        if not isinstance(password_env, str) or not re.fullmatch(
            r"PHASE89_[A-Z0-9_]+", password_env
        ):
            refuse("service password must use a dedicated environment name")
        if not os.environ.get(password_env):
            refuse(f"missing credential environment: {password_env}")
    app_secret_env = application["auth_secret_env"]
    if not isinstance(app_secret_env, str) or not re.fullmatch(
        r"PHASE89_[A-Z0-9_]+", app_secret_env
    ):
        refuse("application secret must use a dedicated environment name")
    if not os.environ.get(app_secret_env):
        refuse(f"missing credential environment: {app_secret_env}")
    return HarnessConfiguration(
        database=database,
        cache=cache,
        application=application,
        harness_id=harness_id,
    )


def apply_harness_environment(config: HarnessConfiguration) -> None:
    """Expose only the checked ephemeral targets before importing the application."""
    database, cache, application = config.database, config.cache, config.application
    os.environ.update(
        {
            "ROMM_DB_DRIVER": database["driver"],
            "DB_HOST": database["host"],
            "DB_PORT": str(database["port"]),
            "DB_NAME": database["name"],
            "DB_USER": database["user"],
            "DB_PASSWD": os.environ[database["password_env"]],
            "REDIS_HOST": cache["host"],
            "REDIS_PORT": str(cache["port"]),
            "REDIS_DB": str(cache["database"]),
            "REDIS_PASSWORD": os.environ[cache["password_env"]],
            "ROMM_AUTH_SECRET_KEY": os.environ[application["auth_secret_env"]],
            "PYTHON_DOTENV_DISABLED": "1",
        }
    )
