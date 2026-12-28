"""Seed actual migrated ZA learning projections in a manifest-owned database."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from phase89_profile_keys import smoke_cases, source_context
from phase89_profile_setup import load_fixture, refuse
from sqlalchemy import bindparam, create_engine, text

TABLES = (
    "platforms",
    "roms",
    "metadata_learning_events",
    "metadata_learning_links",
    "metadata_learning_model_states",
    "metadata_learning_candidates",
    "metadata_learning_candidate_tokens",
    "metadata_catalog_releases",
    "metadata_catalog_generations",
    "metadata_catalog_entries",
    "metadata_catalog_localized_texts",
    "metadata_catalog_community_identity_links",
    "metadata_catalog_community_evidence",
)
COUNT_QUERY = text(
    "SELECT "
    "(SELECT COUNT(*) FROM platforms), (SELECT COUNT(*) FROM roms), "
    "(SELECT COUNT(*) FROM metadata_learning_events), "
    "(SELECT COUNT(*) FROM metadata_learning_links), "
    "(SELECT COUNT(*) FROM metadata_learning_model_states), "
    "(SELECT COUNT(*) FROM metadata_learning_candidates), "
    "(SELECT COUNT(*) FROM metadata_learning_candidate_tokens), "
    "(SELECT COUNT(*) FROM metadata_catalog_releases), "
    "(SELECT COUNT(*) FROM metadata_catalog_generations), "
    "(SELECT COUNT(*) FROM metadata_catalog_entries), "
    "(SELECT COUNT(*) FROM metadata_catalog_localized_texts), "
    "(SELECT COUNT(*) FROM metadata_catalog_community_identity_links), "
    "(SELECT COUNT(*) FROM metadata_catalog_community_evidence)"
)


def _value(seed: str, kind: str, number: int) -> str:
    return hashlib.sha256(f"{seed}:{kind}:{number}".encode()).hexdigest()


def _learning_context(source: str) -> str:
    """Match the resolver's persisted lookup-key representation."""
    return source.replace("-", " ")


def _event_context(scale_name: str, index: int) -> str:
    """Keep candidate evidence related without granting it an exact input key."""
    if scale_name == "smoke" and index in {4, 5}:
        return f"{_learning_context(source_context(scale_name, 4))} evidence {index}"
    return _learning_context(source_context(scale_name, index))


def _event_target(marker: str, scale_name: str, index: int) -> str:
    """Give the candidate case two independent contexts for one target."""
    if scale_name == "smoke" and index in {4, 5}:
        return _value(marker, "candidate-target", 4)[:32]
    return _value(marker, "target", index)[:32]


def _event_features(scale_name: str, index: int) -> str:
    """Seed only the reviewed candidate evidence needed by the smoke contract."""
    if scale_name != "smoke" or index not in {4, 5}:
        return "{}"
    return json.dumps(
        {
            "selected_title": source_context(scale_name, 4),
            "chosen_features": {
                "title_similarity": 0.96 if index == 4 else 0.91,
                "token_overlap": 0.8 if index == 4 else 0.7,
                "sequel_agrees": True,
                "edition_agrees": True,
                "serial_agrees": True,
                "region_agrees": True,
                "language_agrees": True,
            },
        },
        sort_keys=True,
    )


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        refuse(f"missing private seed configuration: {name}")
    assert value is not None
    return value


def _owned(manifest: Path, database: str) -> None:
    try:
        details = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(
            "Phase89 isolated profile refused: seed manifest is unreadable"
        ) from exc
    if (
        details.get("status") not in {"PROVISIONED", "SEEDED"}
        or details.get("database") != database
    ):
        refuse("seed database is not owned by the active harness manifest")


def _insert(connection: Any, table: str, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    if table not in TABLES:
        refuse("seed table is not an approved migrated relation")
    columns = tuple(rows[0])
    statement = text(
        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(':' + key for key in columns)})"  # nosec B608 - table is TABLES-whitelisted
    )
    for row in rows:
        connection.execute(statement, row)


def _counts(scale: dict[str, int]) -> dict[str, int]:
    active = scale["active_confirmations"]
    return {
        "platforms": 1,
        "roms": scale["game_count"],
        "metadata_learning_events": active + scale["retractions"],
        "metadata_learning_links": active,
        "metadata_learning_model_states": 1,
        "metadata_learning_candidates": active,
        "metadata_learning_candidate_tokens": active * scale["token_fan_out"],
        "metadata_catalog_releases": 1,
        "metadata_catalog_generations": scale["community_generations"],
        "metadata_catalog_entries": scale["game_count"],
        "metadata_catalog_localized_texts": scale["localized_description_count"],
        "metadata_catalog_community_identity_links": active,
        "metadata_catalog_community_evidence": active,
    }


def seed(*, fixture: dict[str, Any], scale_name: str, manifest: Path) -> dict[str, Any]:
    """Write deterministic batched rows to relations read by resolver and API."""
    database = _require("PHASE89_SEED_DATABASE")
    _owned(manifest, database)
    scale, expected = fixture["scales"][scale_name], _counts(
        fixture["scales"][scale_name]
    )
    marker = f"{fixture['profile_version']}:{scale_name}"
    engine = create_engine(_require("PHASE89_SEED_DSN"), pool_pre_ping=True)
    with engine.begin() as connection:
        available = connection.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name IN :tables"
            ).bindparams(bindparam("tables", expanding=True)),
            {"tables": list(TABLES)},
        ).scalar_one()
        if available != len(TABLES):
            refuse("migrated database lacks required real learning projections")
        _insert(
            connection,
            "platforms",
            [{"id": 1, "slug": "phase89", "fs_slug": "phase89", "name": "phase89"}],
        )
        games = scale["game_count"]
        for offset in range(0, games, 500):
            rows = []
            for number in range(offset, min(offset + 500, games)):
                source = source_context(scale_name, number)
                rows.append(
                    {
                        "id": number + 1,
                        "platform_id": 1,
                        "fs_name": source,
                        "fs_name_no_tags": source,
                        "fs_name_no_ext": source,
                        "fs_extension": "bin",
                        "fs_path": f"/isolated/{source}.bin",
                        "fs_size_bytes": 0,
                        "incarnation_token": _value(marker, "rom", number)[:32],
                        "name": source,
                    }
                )
            _insert(connection, "roms", rows)
        active = scale["active_confirmations"]
        rom_ids = [
            row[0]
            for row in connection.execute(
                text(
                    "SELECT id FROM roms WHERE platform_id = :platform_id "
                    "AND fs_name LIKE :prefix ORDER BY id"
                ),
                {"platform_id": 1, "prefix": f"phase89-{scale_name}-%"},
            ).all()
        ]
        if len(rom_ids) < active:
            refuse(
                "migrated ROM projection cannot satisfy selected fixture "
                f"({len(rom_ids)} of {games} rows)"
            )
        events = [
            {
                "id": index + 1,
                "idempotency_key": _value(marker, "event", index),
                "kind": "CONFIRM",
                "platform_id": 1,
                "rom_id": rom_ids[index],
                "source_name": source_context(scale_name, index),
                "source_context": _event_context(scale_name, index),
                "target_provider": "frozen",
                "target_id": _event_target(marker, scale_name, index),
                "candidates": "{}",
                "features": _event_features(scale_name, index),
                "model_version": "phase89",
                "is_active": index >= scale["retractions"],
            }
            for index in range(active)
        ]
        _insert(connection, "metadata_learning_events", events)
        _insert(
            connection,
            "metadata_learning_model_states",
            [
                {
                    "scope_key": "global",
                    "model_version": "phase89",
                    "coefficients": "{}",
                    "active_event_count": active,
                    "derived_state_version": 1,
                }
            ],
        )
        candidates: list[dict[str, Any]] = []
        links: list[dict[str, Any]] = []
        tokens: list[dict[str, Any]] = []
        for index in range(active):
            source, target = source_context(scale_name, index), _event_target(
                marker, scale_name, index
            )
            candidates.append(
                {
                    "id": index + 1,
                    "event_id": index + 1,
                    "platform_id": 1,
                    "source_context": _event_context(scale_name, index),
                    "provider": "frozen",
                    "provider_id": target,
                    "selected_title": (
                        source_context(scale_name, 4)
                        if scale_name == "smoke" and index in {4, 5}
                        else source
                    ),
                    "selected_features": _event_features(scale_name, index),
                }
            )
            links.append(
                {
                    "platform_id": 1,
                    "source_context": _event_context(scale_name, index),
                    "provider": "frozen",
                    "provider_id": target,
                    "event_id": index + 1,
                    "is_active": index >= scale["retractions"],
                    "explanation": "learned_from_correction",
                }
            )
            tokens.extend(
                {
                    "candidate_id": index + 1,
                    "platform_id": 1,
                    "token": _value(marker, "token", index * 100 + fan)[:40],
                }
                for fan in range(scale["token_fan_out"])
            )
        _insert(connection, "metadata_learning_candidates", candidates)
        _insert(connection, "metadata_learning_links", links)
        _insert(connection, "metadata_learning_candidate_tokens", tokens)
        retracted = [
            {
                "id": active + index + 1,
                "idempotency_key": _value(marker, "retract", index),
                "kind": "RETRACT",
                "platform_id": 1,
                "rom_id": rom_ids[index],
                "source_name": "retracted",
                "source_context": _learning_context(source_context(scale_name, index)),
                "candidates": "{}",
                "features": "{}",
                "model_version": "phase89",
                "retracted_event_id": index + 1,
                "is_active": False,
            }
            for index in range(scale["retractions"])
        ]
        _insert(connection, "metadata_learning_events", retracted)
        _insert(
            connection,
            "metadata_catalog_releases",
            [
                {
                    "id": 1,
                    "namespace": "phase89",
                    "release_id": "phase89",
                    "schema_version": "1",
                    "release_sequence": 1,
                    "manifest_digest": _value(marker, "release", 0),
                    "trust_level": "local",
                    "source_label": "frozen",
                    "is_delta": False,
                }
            ],
        )
        generations = [
            {
                "id": index + 1,
                "release_id": 1,
                "manifest_digest": _value(marker, "generation", index),
                "state": "ACTIVE" if index == 0 else "RETIRED",
                "entry_count": games,
                "community_projection_version": index + 1,
            }
            for index in range(scale["community_generations"])
        ]
        _insert(connection, "metadata_catalog_generations", generations)
        entries = [
            {
                "id": index + 1,
                "generation_id": 1,
                "catalog_id": _value(marker, "catalog", index)[:32],
                "revision": 1,
                "state": "ACTIVE",
                "kind": "game",
                "title": f"phase89-{index:06d}",
                "platform_key": "phase89",
                "variant": "{}",
                "aliases": "[]",
                "fields": "{}",
            }
            for index in range(games)
        ]
        _insert(connection, "metadata_catalog_entries", entries)
        texts = [
            {
                "entry_id": index % games + 1,
                "field": "description",
                "locale": f"x-{index}",
                "value": _value(marker, "text", index),
                "provenance": "{}",
            }
            for index in range(scale["localized_description_count"])
        ]
        _insert(connection, "metadata_catalog_localized_texts", texts)
        identities = [
            {
                "id": index + 1,
                "generation_id": 1,
                "catalog_id": _value(marker, "catalog", index)[:32],
                "identity_namespace": "frozen",
                "identity_value": _value(marker, "identity", index)[:32],
                "platform_key": "phase89",
                "provider_namespace": "frozen",
                "provider_id": _value(marker, "target", index)[:32],
                "revision": 1,
            }
            for index in range(active)
        ]
        _insert(connection, "metadata_catalog_community_identity_links", identities)
        evidence = [
            {
                "generation_id": 1,
                "identity_link_id": index + 1,
                "evidence_key": _value(marker, "evidence", index),
                "platform_key": "phase89",
                "provider_namespace": "frozen",
                "provider_id": _value(marker, "target", index)[:32],
                "original_context": "{}",
                "aliases": "[]",
                "provenance": "{}",
                "revision": 1,
                "state": (
                    "CONFLICTED"
                    if index < scale["contradictory_evidence"]
                    else "ACTIVE"
                ),
            }
            for index in range(active)
        ]
        _insert(connection, "metadata_catalog_community_evidence", evidence)
        actual = dict(zip(TABLES, connection.execute(COUNT_QUERY).one(), strict=True))
    if actual != expected:
        refuse("real-table seed counts do not match the selected fixture")
    cases = smoke_cases() if scale_name == "smoke" else {}
    return {
        "counts": actual,
        "tables": list(TABLES),
        "seed_case_indices": cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--scale", choices=("smoke", "100k", "500k"), required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            seed(
                fixture=load_fixture(args.fixture),
                scale_name=args.scale,
                manifest=args.manifest,
            ),
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
