"""Deterministic positive-list projection for locally curated catalog drafts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Iterable

from handler.metadata_catalog.package import CatalogEntryInput, CatalogManifest


@dataclass(frozen=True)
class CatalogExport:
    manifest: bytes
    shards: dict[str, bytes]


def export_catalog(
    *,
    namespace: str,
    release_id: str,
    release_sequence: int,
    entries: Iterable[CatalogEntryInput],
    schema_version: str = "1",
    mode: str = "snapshot",
    base_manifest_digest: str | None = None,
) -> CatalogExport:
    """Serialize only validated catalog DTOs, never ORM or provider objects."""
    if mode == "delta" and base_manifest_digest is None:
        raise ValueError("new deltas require a base manifest digest")
    if mode != "delta" and base_manifest_digest is not None:
        raise ValueError("only deltas may declare a base manifest digest")
    rows = [
        json.dumps(
            entry.model_dump(mode="json"),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        for entry in entries
    ]
    shard_name = "entries-00001.jsonl"
    shard = b"\n".join(rows) + (b"\n" if rows else b"")
    manifest = CatalogManifest(
        dataset_namespace=namespace,
        schema_version=schema_version,
        release_id=release_id,
        release_sequence=release_sequence,
        mode=mode,
        base_manifest_digest=base_manifest_digest,
        min_app_version="1",
        max_app_version="1",
        shards=[
            {
                "name": shard_name,
                "size_bytes": len(shard),
                "digest": hashlib.sha256(shard).hexdigest(),
                "entries": len(rows),
            }
        ],
        license={},
        publisher={},
    )
    manifest_bytes = json.dumps(
        manifest.model_dump(mode="json", exclude_none=True),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return CatalogExport(manifest=manifest_bytes, shards={shard_name: shard})
