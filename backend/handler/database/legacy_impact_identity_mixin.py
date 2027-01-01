from __future__ import annotations

import hashlib
import struct
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from exceptions.storage_exceptions import StorageResolutionError
from models.rom import Rom, RomFile

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from models.storage import LegacyDetectionSourceIdentity

from .legacy_migration_common import _IMPACT_CODES, _LegacyCatalogSelection

if TYPE_CHECKING:
    from handler.storage.legacy_migration import (
        LegacyImpactPlannedEffects,
        LegacyImpactProblem,
        LegacyMigrationImpact,
    )


class LegacyImpactIdentityMixin:
    @staticmethod
    def _impact_problem(code: str | None, count: int = 1) -> LegacyImpactProblem:
        from handler.storage.legacy_migration import LegacyImpactProblem

        return LegacyImpactProblem(
            code if code in _IMPACT_CODES else "canonical_layout_missing", count
        )

    @staticmethod
    def _zero_effects() -> LegacyImpactPlannedEffects:
        from handler.storage.legacy_migration import LegacyImpactPlannedEffects

        return LegacyImpactPlannedEffects(0, 0, 0, 0, 0)

    @classmethod
    def _manual_impact(cls, result, code: str | None) -> LegacyMigrationImpact:
        from handler.storage.legacy_migration import (
            LegacyImpactProposedMapping,
            LegacyMigrationImpact,
        )

        proposed = (
            LegacyImpactProposedMapping(
                result.platform_id,
                result.storage_root_id,
                result.proposed_relative_path,
            )
            if result.proposed_relative_path is not None
            else None
        )
        return LegacyMigrationImpact(
            "manual_mapping_required",
            proposed,
            0,
            0,
            (cls._impact_problem(code),),
            cls._zero_effects(),
            None,
        )

    @staticmethod
    def _lock_catalog(
        session: Session, platform_id: int
    ) -> tuple[list[Rom], list[RomFile]]:
        roms = list(
            session.scalars(
                select(Rom)
                .where(Rom.platform_id == platform_id)
                .order_by(Rom.id)
                .with_for_update(of=Rom)
            ).all()
        )
        rom_ids = [rom.id for rom in roms]
        files = (
            list(
                session.scalars(
                    select(RomFile)
                    .where(RomFile.rom_id.in_(rom_ids))
                    .order_by(RomFile.id)
                    .with_for_update(of=RomFile)
                ).all()
            )
            if rom_ids
            else []
        )
        return roms, files

    @staticmethod
    def _lock_source_identity_digests(
        session: Session, result_id: int
    ) -> tuple[str, ...]:
        return tuple(
            session.scalars(
                select(LegacyDetectionSourceIdentity.identity_digest)
                .where(LegacyDetectionSourceIdentity.detection_result_id == result_id)
                .order_by(LegacyDetectionSourceIdentity.identity_digest)
                .with_for_update()
            ).all()
        )

    @staticmethod
    def _catalog_source_identity(
        fs_slug: str, path: str, name: str
    ) -> tuple[str, str] | None:
        from handler.filesystem.storage_resolver import normalize_relative_path
        from handler.storage.legacy_migration import _source_identity_digest

        if type(path) is not str or type(name) is not str:
            return None
        logical = "/".join(part for part in (path, name) if part)
        if not logical or "\\" in logical or "\0" in logical:
            return None
        parts = logical.split("/")
        if not parts or parts[0] != fs_slug:
            return None
        try:
            normalized = normalize_relative_path(logical)
        except StorageResolutionError:
            return None
        if normalized != logical:
            return None
        relative_identity = "/".join(parts[1:])
        try:
            digest = _source_identity_digest(relative_identity).hex()
        except ValueError:
            return None
        return relative_identity, digest

    @classmethod
    def _select_catalog(
        cls,
        fs_slug: str,
        roms: list[Rom],
        rom_files: list[RomFile],
        persisted_identity_digests: tuple[str, ...],
    ) -> _LegacyCatalogSelection:
        from handler.storage.legacy_migration import LegacyImpactProblem

        digest_set = frozenset(persisted_identity_digests)
        identities: dict[str, list[tuple[Rom, str]]] = {}
        observed_files: list[tuple[RomFile, str]] = []
        unsafe = 0
        for rom in roms:
            identity = cls._catalog_source_identity(fs_slug, rom.fs_path, rom.fs_name)
            if identity is None:
                unsafe += 1
                continue
            relative_identity, digest = identity
            identities.setdefault(relative_identity, []).append((rom, digest))
        for rom_file in rom_files:
            identity = cls._catalog_source_identity(
                fs_slug, rom_file.file_path, rom_file.file_name
            )
            if identity is not None and identity[1] in digest_set:
                observed_files.append((rom_file, identity[0]))
        ambiguous = sum(
            len(matches) for matches in identities.values() if len(matches) > 1
        )
        selected_rom_ids = frozenset(
            rom.id
            for relative_identity, matches in identities.items()
            if len(matches) == 1
            for rom, digest in matches
            if digest in digest_set
            or any(
                rom_file.rom_id == rom.id
                and child_identity.startswith(f"{relative_identity}/")
                for rom_file, child_identity in observed_files
            )
        )
        selected_file_ids = frozenset(
            rom_file.id
            for rom_file, _relative_identity in observed_files
            if rom_file.rom_id in selected_rom_ids
        )
        problems = []
        if unsafe:
            problems.append(LegacyImpactProblem("unsafe_catalog_identity", unsafe))
        if ambiguous:
            problems.append(
                LegacyImpactProblem("ambiguous_catalog_identity", ambiguous)
            )
        return _LegacyCatalogSelection(
            selected_rom_ids,
            selected_file_ids,
            len(roms) - len(selected_rom_ids),
            tuple(problems),
            persisted_identity_digests,
            tuple(roms),
            tuple(rom_files),
        )

    @staticmethod
    def _catalog_fingerprint(session: Session, platform_id: int) -> str:
        rom_rows = session.execute(
            select(Rom.id, Rom.fs_path, Rom.fs_name, Rom.missing_from_fs)
            .where(Rom.platform_id == platform_id)
            .order_by(Rom.id)
        ).all()
        rom_ids = [row.id for row in rom_rows]
        file_rows = (
            session.execute(
                select(
                    RomFile.id,
                    RomFile.rom_id,
                    RomFile.file_path,
                    RomFile.file_name,
                    RomFile.missing_from_fs,
                )
                .where(RomFile.rom_id.in_(rom_ids))
                .order_by(RomFile.id)
            ).all()
            if rom_ids
            else []
        )
        records = [
            (
                "rom",
                row.id,
                row.fs_path,
                row.fs_name,
                row.missing_from_fs,
            )
            for row in rom_rows
        ] + [
            (
                "rom_file",
                row.id,
                str(row.rom_id),
                "/".join(part for part in (row.file_path, row.file_name) if part),
                row.missing_from_fs,
            )
            for row in file_rows
        ]
        digest = hashlib.sha256(b"romm-legacy-catalog-v1\0")
        for record in sorted(records, key=lambda item: (item[0], item[1])):
            for value in record:
                if isinstance(value, bool):
                    part = b"\1" if value else b"\0"
                elif isinstance(value, int):
                    part = struct.pack(">Q", value)
                else:
                    part = value.encode("utf-8", errors="surrogateescape")
                digest.update(struct.pack(">Q", len(part)))
                digest.update(part)
        return digest.hexdigest()
