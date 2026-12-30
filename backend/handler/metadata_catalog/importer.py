"""Transactional generation staging and explicit activation for catalog packages."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from handler.metadata_catalog.import_projection import project_entries
from handler.metadata_catalog.package import (
    BATCH_SIZE,
    CatalogEntryInput,
    stable_evidence_key,
    validate_package_files,
)
from handler.metadata_catalog.trust import verify_ed25519_signature
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogIdentifier,
    CatalogLocalizedText,
    CatalogRelationship,
    CatalogRelease,
    CatalogTrustLevel,
)


class CatalogImportConflict(ValueError):
    """A release ID was reused with bytes different from its prior import."""


def stage_package(
    session: Session,
    *,
    manifest_raw: bytes,
    shard_files: Mapping[str, bytes],
    source_label: str,
    trust_level: CatalogTrustLevel,
    signature_b64: str | None = None,
    trusted_public_key_b64: str | None = None,
) -> CatalogGeneration:
    """Validate a complete package before its inactive generation is written.

    Official trust requires a deployment-configured key.  Local packages stay
    local even when their manifest claims an official namespace or publisher.
    """
    if trust_level is CatalogTrustLevel.OFFICIAL:
        if not signature_b64:
            raise CatalogImportConflict("official package has no signature")
        verify_ed25519_signature(
            manifest_bytes=manifest_raw,
            signature_b64=signature_b64,
            trusted_public_key_b64=trusted_public_key_b64,
        )
    manifest, entries = validate_package_files(manifest_raw, shard_files)
    if trust_level is CatalogTrustLevel.LOCAL:
        official_release = session.scalar(
            select(CatalogRelease.id).where(
                CatalogRelease.namespace == manifest.dataset_namespace,
                CatalogRelease.trust_level == CatalogTrustLevel.OFFICIAL,
            )
        )
        if official_release is not None:
            raise CatalogImportConflict(
                "local package cannot replace an official catalog namespace"
            )
    digest = hashlib.sha256(manifest_raw).hexdigest()
    # Validate bytes and trust first, then allow an already imported immutable release
    # to be retried even when that release has since become the active generation.
    existing_release = session.scalar(
        select(CatalogRelease).where(
            CatalogRelease.namespace == manifest.dataset_namespace,
            CatalogRelease.release_id == manifest.release_id,
        )
    )
    if existing_release:
        if (
            existing_release.manifest_digest != digest
            or existing_release.trust_level != trust_level
        ):
            raise CatalogImportConflict(
                "release identifier has different bytes or trust"
            )
        existing_generation = session.scalar(
            select(CatalogGeneration).where(
                CatalogGeneration.release_id == existing_release.id,
                CatalogGeneration.manifest_digest == digest,
            )
        )
        if existing_generation:
            return existing_generation
    entries_to_stage: Iterable[CatalogEntryInput] = entries
    if manifest.mode == "delta":
        if manifest.source_manifest_digest is not None:
            raise CatalogImportConflict("delta cannot declare a snapshot source")
        base = session.execute(
            select(CatalogGeneration, CatalogRelease)
            .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
            .where(
                CatalogRelease.namespace == manifest.dataset_namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            )
            .with_for_update()
        ).one_or_none()
        if base is None:
            raise CatalogImportConflict("a delta requires an active base generation")
        base_generation, base_release = base
        if (
            trust_level is CatalogTrustLevel.OFFICIAL
            and base_release.trust_level is not CatalogTrustLevel.OFFICIAL
        ):
            raise CatalogImportConflict("official delta requires an official base")
        # Historical unbound manifests remain importable; newly exported deltas
        # carry the signed digest and must match the exact active predecessor.
        if manifest.base_manifest_digest is not None:
            if manifest.base_manifest_digest != base_generation.manifest_digest:
                raise CatalogImportConflict(
                    "delta base manifest does not match active generation"
                )
            if manifest.release_sequence != base_release.release_sequence + 1:
                raise CatalogImportConflict(
                    "delta release sequence does not follow its base"
                )
        entries_to_stage = _materialize_delta(
            session, manifest.dataset_namespace, entries
        )
    elif manifest.base_manifest_digest is not None:
        raise CatalogImportConflict("snapshot cannot declare a delta base")
    return stage_generation(
        session,
        namespace=manifest.dataset_namespace,
        release_name=manifest.release_id,
        schema_version=manifest.schema_version,
        release_sequence=manifest.release_sequence,
        manifest_digest=digest,
        source_label=source_label,
        trust_level=trust_level,
        is_delta=manifest.mode == "delta",
        base_manifest_digest=manifest.base_manifest_digest
        or manifest.source_manifest_digest,
        entries=entries_to_stage,
    )


def _materialize_delta(
    session: Session,
    namespace: str,
    delta_entries: list[CatalogEntryInput],
) -> Iterable[CatalogEntryInput]:
    """Overlay an explicit delta on the active snapshot without deletion by absence."""
    active_generation = session.scalar(
        select(CatalogGeneration)
        .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
        .where(
            CatalogRelease.namespace == namespace,
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
        )
    )
    if active_generation is None:
        raise CatalogImportConflict("a delta requires an active base generation")
    updates = {entry.catalog_id: entry for entry in delta_entries}
    last_id = 0
    while True:
        base_entries = list(
            session.scalars(
                select(CatalogEntry)
                .where(
                    CatalogEntry.generation_id == active_generation.id,
                    CatalogEntry.id > last_id,
                )
                .order_by(CatalogEntry.id)
                .limit(BATCH_SIZE)
            )
        )
        if not base_entries:
            break
        unchanged = [entry for entry in base_entries if entry.catalog_id not in updates]
        projected = project_entries(session, unchanged)
        for entry in base_entries:
            if entry.catalog_id in updates:
                yield updates.pop(entry.catalog_id)
            else:
                yield projected[entry.id]
        last_id = base_entries[-1].id
    yield from updates.values()


def entry_input_from_database(
    session: Session, entry: CatalogEntry
) -> CatalogEntryInput:
    """Reconstruct a single entry using the same bounded projection path."""
    return project_entries(session, [entry])[entry.id]


def stage_generation(
    session: Session,
    *,
    namespace: str,
    release_name: str,
    schema_version: str,
    release_sequence: int,
    manifest_digest: str,
    source_label: str,
    trust_level: CatalogTrustLevel,
    is_delta: bool,
    entries: Iterable[CatalogEntryInput],
    base_manifest_digest: str | None = None,
) -> CatalogGeneration:
    """Write a fully inactive generation, preserving an active predecessor."""
    release = session.scalar(
        select(CatalogRelease).where(
            CatalogRelease.namespace == namespace,
            CatalogRelease.release_id == release_name,
        )
    )
    if release and release.manifest_digest != manifest_digest:
        raise CatalogImportConflict("release identifier has different manifest bytes")
    if release:
        existing = session.scalar(
            select(CatalogGeneration).where(
                CatalogGeneration.release_id == release.id,
                CatalogGeneration.manifest_digest == manifest_digest,
            )
        )
        if existing:
            return existing
    else:
        release = CatalogRelease(
            namespace=namespace,
            release_id=release_name,
            schema_version=schema_version,
            release_sequence=release_sequence,
            manifest_digest=manifest_digest,
            source_label=source_label,
            trust_level=trust_level,
            is_delta=is_delta,
        )
        session.add(release)
        session.flush()

    generation = CatalogGeneration(
        release_id=release.id,
        manifest_digest=manifest_digest,
        base_manifest_digest=base_manifest_digest,
        state=CatalogGenerationState.STAGED,
    )
    session.add(generation)
    session.flush()
    count = 0
    for entry_input in entries:
        _stage_entry(session, generation.id, entry_input, namespace)
        count += 1
        if count % BATCH_SIZE == 0:
            session.flush()
    generation.entry_count = count
    generation.state = CatalogGenerationState.VERIFIED
    return generation


def _stage_entry(
    session: Session, generation_id: int, value: CatalogEntryInput, namespace: str
) -> None:
    entry = CatalogEntry(
        generation_id=generation_id,
        catalog_id=value.catalog_id,
        revision=value.revision,
        state=(
            CatalogEntryState.TOMBSTONED
            if value.tombstone
            else CatalogEntryState.ACTIVE
        ),
        kind=value.kind,
        title=value.title,
        platform_key=value.platform_key,
        aliases=value.aliases,
        fields=value.fields,
    )
    session.add(entry)
    session.flush()
    for identifier in value.identifiers:
        session.add(CatalogIdentifier(entry_id=entry.id, **identifier.model_dump()))
    for field, texts in value.texts.items():
        for text in texts:
            session.add(
                CatalogLocalizedText(
                    entry_id=entry.id,
                    field=field,
                    locale=text.locale,
                    value=text.value,
                    provenance=text.provenance,
                )
            )
    for relationship in value.relationships:
        session.add(
            CatalogRelationship(
                entry_id=entry.id,
                target_catalog_id=relationship["catalog_id"],
                relation=relationship["relation"],
            )
        )
    links: dict[tuple[str, str, str, str, str], CatalogCommunityIdentityLink] = {}
    for evidence in value.learning_evidence:
        key = (
            evidence.identity.namespace,
            evidence.identity.value,
            evidence.identity.platform_key,
            evidence.provider.namespace,
            evidence.provider.value,
        )
        identity_link = links.get(key)
        if identity_link is None:
            identity_link = CatalogCommunityIdentityLink(
                generation_id=generation_id,
                catalog_id=value.catalog_id,
                identity_namespace=evidence.identity.namespace,
                identity_value=evidence.identity.value,
                platform_key=evidence.identity.platform_key,
                provider_namespace=evidence.provider.namespace,
                provider_id=evidence.provider.value,
                revision=evidence.revision,
            )
            session.add(identity_link)
            session.flush()
            links[key] = identity_link
        session.add(
            CatalogCommunityEvidence(
                generation_id=generation_id,
                identity_link_id=identity_link.id,
                evidence_key=stable_evidence_key(namespace, evidence),
                platform_key=evidence.identity.platform_key,
                provider_namespace=evidence.provider.namespace,
                provider_id=evidence.provider.value,
                original_context=evidence.original_context.model_dump(mode="json"),
                aliases=evidence.aliases,
                provenance=evidence.provenance.model_dump(mode="json"),
                revision=evidence.revision,
                valid_from=evidence.valid_from,
                valid_until=evidence.valid_until,
                state=CatalogCommunityEvidenceState(evidence.state),
                retracted_evidence_key=evidence.retracted_evidence_key,
                conflict_reason=evidence.conflict_reason,
            )
        )


def activate_generation(session: Session, generation_id: int) -> CatalogGeneration:
    """Select only a verified generation after retiring the prior active state."""
    generation = session.get(CatalogGeneration, generation_id)
    if generation is None or generation.state not in {
        CatalogGenerationState.VERIFIED,
        CatalogGenerationState.ACTIVE,
    }:
        raise ValueError("only a verified catalog generation can be activated")
    release = session.get(CatalogRelease, generation.release_id)
    assert release is not None
    namespace_release_ids = select(CatalogRelease.id).where(
        CatalogRelease.namespace == release.namespace
    )
    # Serialize activation with a delta importer holding the active base lock.
    active = list(
        session.scalars(
            select(CatalogGeneration)
            .where(
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
                CatalogGeneration.release_id.in_(namespace_release_ids),
            )
            .with_for_update()
        )
    )
    if (
        release.is_delta
        and generation.base_manifest_digest
        and generation.state != CatalogGenerationState.ACTIVE
    ):
        if (
            len(active) != 1
            or active[0].manifest_digest != generation.base_manifest_digest
        ):
            raise ValueError("delta base manifest no longer active")
    session.execute(
        update(CatalogGeneration)
        .where(
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            CatalogGeneration.release_id.in_(namespace_release_ids),
        )
        .values(state=CatalogGenerationState.RETIRED)
    )
    current_version = session.scalar(
        select(func.max(CatalogGeneration.community_projection_version))
        .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
        .where(CatalogRelease.namespace == release.namespace)
    )
    from handler.metadata_catalog.editorial_namespace_revision import (
        bump_global_projection_revision,
    )

    bump_global_projection_revision(session)
    generation.community_projection_version = (current_version or 0) + 1
    generation.state = CatalogGenerationState.ACTIVE
    return generation


def fail_generation(
    session: Session, generation_id: int, *, reason: str
) -> CatalogGeneration:
    """Invalidate a failed inactive projection without altering personal evidence."""
    generation = session.get(CatalogGeneration, generation_id)
    if generation is None or generation.state not in {
        CatalogGenerationState.STAGED,
        CatalogGenerationState.VERIFIED,
    }:
        raise ValueError("only an inactive catalog generation can fail")
    release = session.get(CatalogRelease, generation.release_id)
    assert release is not None
    current_version = session.scalar(
        select(func.max(CatalogGeneration.community_projection_version))
        .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
        .where(CatalogRelease.namespace == release.namespace)
    )
    generation.community_projection_version = (current_version or 0) + 1
    generation.state = CatalogGenerationState.FAILED
    generation.failure_reason = reason[:1000]
    return generation
