"""Deterministically seed only a nonce-owned Phase 89 MariaDB schema.

This tool deliberately knows no application configuration.  The harness passes
one reviewed fixture, scale and private database DSN through its environment.
It is intentionally not an application bootstrap or a developer data seed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from phase89_profile_setup import load_fixture, refuse
from sqlalchemy import create_engine, text


def _required_environment(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        refuse(f"missing private seed configuration: {name}")
    assert value is not None
    return value


def _schema_name(nonce: str) -> str:
    if not re.fullmatch(r"[a-f0-9]{16,64}", nonce):
        refuse("seed nonce must be lowercase hexadecimal")
    return f"za_phase89_{nonce}"


def _seed_value(seed: str, table: str, index: int) -> str:
    """Return an opaque deterministic synthetic token, never a game value."""
    return hashlib.sha256(f"{seed}:{table}:{index}".encode()).hexdigest()


def _expected_counts(scale: dict[str, int]) -> dict[str, int]:
    return {
        "phase89_games": scale["game_count"],
        "phase89_localized_descriptions": scale["localized_description_count"],
        "phase89_confirmations": scale["active_confirmations"],
        "phase89_retractions": scale["retractions"],
        "phase89_contradictory_evidence": scale["contradictory_evidence"],
        "phase89_generations": scale["community_generations"],
        "phase89_history": scale["history_events"],
        "phase89_candidate_tokens": scale["game_count"] * scale["token_fan_out"],
    }


def seed(*, fixture: dict[str, Any], scale_name: str, nonce: str) -> dict[str, int]:
    """Create bounded synthetic relational tables and prove every declared count.

    The compact generic rows retain the profile's relation/cardinality pressure
    without encoding real names, paths, provider values or user credentials.
    """
    schema = _schema_name(nonce)
    dsn = _required_environment("PHASE89_SEED_DSN")
    engine = create_engine(dsn, pool_pre_ping=True)
    counts = _expected_counts(fixture["scales"][scale_name])
    seed_material = f"{fixture['profile_version']}:{scale_name}"
    with engine.begin() as connection:
        connection.execute(
            text(f"DROP DATABASE IF EXISTS `{schema}`")
        )  # nosec B608 - nonce is regex-validated
        connection.execute(
            text(f"CREATE DATABASE `{schema}`")
        )  # nosec B608 - nonce is regex-validated
        connection.execute(
            text(f"USE `{schema}`")
        )  # nosec B608 - nonce is regex-validated
        for table, count in counts.items():
            connection.execute(
                text(
                    f"CREATE TABLE `{table}` (id BIGINT PRIMARY KEY, value_hash CHAR(64) NOT NULL)"  # nosec B608 - fixture-derived fixed map
                )
            )
            # Recursive CTE bulk insert avoids external files and all host paths.
            connection.execute(
                text(
                    f"INSERT INTO `{table}` (id, value_hash) "  # nosec B608 - table comes only from the fixed expected-count map
                    "WITH RECURSIVE seq AS (SELECT 1 AS id UNION ALL "
                    "SELECT id + 1 FROM seq WHERE id < :count) "
                    "SELECT id, SHA2(CONCAT(:seed, ':', id), 256) FROM seq"
                ),  # nosec B608 - table comes only from the fixed expected-count map
                {"count": count, "seed": _seed_value(seed_material, table, 0)},
            )
        actual = {
            table: int(
                connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM `{table}`"  # nosec B608 - table comes only from the fixed expected-count map
                    )  # nosec B608 - table comes only from the fixed expected-count map
                ).scalar_one()  # nosec B608 - fixture-derived fixed map
            )
            for table in counts
        }
    if actual != counts:
        refuse("selected seed counts do not match the reviewed fixture")
    return actual


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--scale", choices=("100k", "500k"), required=True)
    parser.add_argument("--nonce", required=True)
    args = parser.parse_args()
    fixture = load_fixture(args.fixture)
    print(
        json.dumps(
            {"counts": seed(fixture=fixture, scale_name=args.scale, nonce=args.nonce)},
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
