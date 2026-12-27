"""Transactional generation staging and explicit activation for catalog packages."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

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
    if manifest.mode == "delta":
        entries = list(_materialize_delta(session, manifest.dataset_namespace, entries))
    return stage_generation(
        session,
        namespace=manifest.dataset_namespace,
        release_name=manifest.release_id,
        schema_version=manifest.schema_version,
        release_sequence=manifest.release_sequence,
        manifest_digest=hashlib.sha256(manifest_raw).hexdigest(),
        source_label=source_label,
        trust_level=trust_level,
        is_delta=manifest.mode == "delta",
        entries=entries,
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
    base_entries = session.scalars(
        select(CatalogEntry)
        .where(CatalogEntry.generation_id == active_generation.id)
        .order_by(CatalogEntry.id)
    )
    for entry in base_entries:
        yield updates.pop(entry.catalog_id, entry_input_from_database(session, entry))
    yield from updates.values()


def entry_input_from_database(
    session: Session, entry: CatalogEntry
) -> CatalogEntryInput:
    texts: dict[str, list[dict[str, object]]] = {}
    for text in session.scalars(
        select(CatalogLocalizedText).where(CatalogLocalizedText.entry_id == entry.id)
    ):
        texts.setdefault(text.field, []).append(
            {
                "locale": text.locale,
                "value": text.value,
                "provenance": text.provenance,
            }
        )
    evidence_rows = session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityEvidence.identity_link_id
            == CatalogCommunityIdentityLink.id,
        )
        .where(CatalogCommunityEvidence.generation_id == entry.generation_id)
    )
    learning_evidence = []
    for evidence, identity_link in evidence_rows:
        if identity_link.catalog_id != entry.catalog_id:
            continue
        learning_evidence.append(
            {
                "identity": {
                    "namespace": identity_link.identity_namespace,
                    "value": identity_link.identity_value,
                    "platform_key": identity_link.platform_key,
                },
                "provider": {
                    "namespace": evidence.provider_namespace,
                    "value": evidence.provider_id,
                },
                "original_context": evidence.original_context,
                "aliases": evidence.aliases,
                "provenance": evidence.provenance,
                "revision": evidence.revision,
                "valid_from": evidence.valid_from,
                "valid_until": evidence.valid_until,
                "state": evidence.state.value,
                "retracted_evidence_key": evidence.retracted_evidence_key,
                "conflict_reason": evidence.conflict_reason,
            }
        )
    return CatalogEntryInput(
        catalog_id=entry.catalog_id,
        revision=entry.revision,
        kind=entry.kind,
        title=entry.title,
        platform_key=entry.platform_key,
        aliases=entry.aliases,
        identifiers=[
            {
                "namespace": identifier.namespace,
                "value": identifier.value,
                "platform_key": identifier.platform_key,
                "context": identifier.context,
            }
            for identifier in session.scalars(
                select(CatalogIdentifier).where(CatalogIdentifier.entry_id == entry.id)
            )
        ],
        texts=texts,
        relationships=[
            {
                "catalog_id": relationship.target_catalog_id,
                "relation": relationship.relation,
            }
            for relationship in session.scalars(
                select(CatalogRelationship).where(
                    CatalogRelationship.entry_id == entry.id
                )
            )
        ],
        fields=entry.fields,
        learning_evidence=learning_evidence,
        tombstone=entry.state is CatalogEntryState.TOMBSTONED,
    )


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
        state=CatalogGenerationState.STAGED,
    )
    session.add(generation)
    session.flush()
    count = 0
    for entry_input in entries:
        _stage_entry(session, generation.id, entry_input)
        count += 1
        if count % BATCH_SIZE == 0:
            session.flush()
    generation.entry_count = count
    generation.state = CatalogGenerationState.VERIFIED
    return generation


def _stage_entry(
    session: Session, generation_id: int, value: CatalogEntryInput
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
    for evidence in value.learning_evidence:
        identity_link = session.scalar(
            select(CatalogCommunityIdentityLink).where(
                CatalogCommunityIdentityLink.generation_id == generation_id,
                CatalogCommunityIdentityLink.catalog_id == value.catalog_id,
                CatalogCommunityIdentityLink.identity_namespace
                == evidence.identity.namespace,
                CatalogCommunityIdentityLink.identity_value == evidence.identity.value,
                CatalogCommunityIdentityLink.platform_key
                == evidence.identity.platform_key,
                CatalogCommunityIdentityLink.provider_namespace
                == evidence.provider.namespace,
                CatalogCommunityIdentityLink.provider_id == evidence.provider.value,
            )
        )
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
        session.add(
            CatalogCommunityEvidence(
                generation_id=generation_id,
                identity_link_id=identity_link.id,
                evidence_key=stable_evidence_key(
                    _generation_namespace(session, generation_id), evidence
                ),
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


def _generation_namespace(session: Session, generation_id: int) -> str:
    """Resolve the release namespace once staging has assigned a generation ID."""
    namespace = session.scalar(
        select(CatalogRelease.namespace)
        .join(CatalogGeneration, CatalogGeneration.release_id == CatalogRelease.id)
        .where(CatalogGeneration.id == generation_id)
    )
    if namespace is None:
        raise CatalogImportConflict("generation has no catalog namespace")
    return namespace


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
