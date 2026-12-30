"""Batch checks for individually reviewed identifiers and public evidence."""

from datetime import UTC, datetime

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.curation import _parse_evidence, _parse_json_field
from handler.metadata_catalog.package import (
    CatalogIdentifierInput,
    community_evidence_independence_key,
    format_utc_timestamp,
    stable_evidence_key,
)
from handler.metadata_catalog.publication_provenance import (
    public_label,
    public_reference,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogIdentifier,
)
from models.metadata_catalog_identifier_review import (
    CatalogIdentifierContributionDecision,
)
from models.metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictGroup,
)


def _evidence_independence(item) -> str:
    return community_evidence_independence_key(
        identity_namespace=item.identity.namespace,
        identity_value=item.identity.value,
        platform_key=item.identity.platform_key,
        provider_namespace=item.provider.namespace,
        provider_id=item.provider.value,
        original_context=item.original_context.model_dump(mode="json"),
        provenance_source_namespace=item.provenance.source_namespace,
        provenance_source_release=item.provenance.source_release,
        revision=item.revision,
    )


def extra_candidate_outcomes(
    session: Session,
    namespace: str,
    generation_id: int,
    rows: list,
    entries: dict,
    complete_new: set[str],
) -> dict[int, str]:
    """Return added/unchanged/unknown without inferring a missing decision."""
    fields = [
        field
        for field, _ in rows
        if field.field in {"identifiers", "learning_evidence"}
    ]
    if not fields:
        return {}
    entry_ids = [entry.id for entry in entries.values()]
    catalog_ids = list(entries)
    identifiers: dict[int, list[CatalogIdentifier]] = {}
    for item in session.scalars(
        select(CatalogIdentifier).where(CatalogIdentifier.entry_id.in_(entry_ids))
    ):
        identifiers.setdefault(item.entry_id, []).append(item)
    evidence: dict[
        str, list[tuple[CatalogCommunityEvidence, CatalogCommunityIdentityLink]]
    ] = {}
    for item, link in session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityIdentityLink.id
            == CatalogCommunityEvidence.identity_link_id,
        )
        .where(
            CatalogCommunityEvidence.generation_id == generation_id,
            CatalogCommunityIdentityLink.generation_id == generation_id,
            CatalogCommunityIdentityLink.catalog_id.in_(catalog_ids),
        )
    ):
        evidence.setdefault(link.catalog_id, []).append((item, link))
    identity_fields = [field for field in fields if field.field == "identifiers"]
    decisions = {}
    if identity_fields:
        decisions = {
            (row.field_id, row.revision): row
            for row in session.scalars(
                select(CatalogIdentifierContributionDecision).where(
                    tuple_(
                        CatalogIdentifierContributionDecision.field_id,
                        CatalogIdentifierContributionDecision.revision,
                    ).in_([(field.id, field.revision) for field in identity_fields]),
                    CatalogIdentifierContributionDecision.generation_id
                    == generation_id,
                )
            )
        }
    group_ids = {
        group_id
        for decision in decisions.values()
        for group_id in (decision.provider_group_id, decision.identity_group_id)
        if group_id
    }
    groups = (
        {
            group.id: group.revision
            for group in session.scalars(
                select(CatalogIdentityConflictGroup).where(
                    CatalogIdentityConflictGroup.generation_id == generation_id,
                    CatalogIdentityConflictGroup.id.in_(group_ids),
                )
            )
        }
        if group_ids
        else {}
    )
    build = (
        session.get(CatalogIdentityConflictBuild, generation_id)
        if identity_fields
        else None
    )
    now = format_utc_timestamp(datetime.now(UTC))
    prepared_evidence = {}
    for field, _ in rows:
        if field.field != "learning_evidence":
            continue
        try:
            parsed = _parse_evidence(field)
            if len(parsed) != 1:
                continue
            item = parsed[0]
            if (
                item.state != "active"
                or (item.valid_from and item.valid_from > now)
                or (item.valid_until and item.valid_until <= now)
                or not all(
                    public_reference(value)
                    for value in item.provenance.model_dump().values()
                )
            ):
                continue
            prepared_evidence[field.id] = (item, _evidence_independence(item))
        except (KeyError, TypeError, ValueError):
            continue
    from handler.metadata_catalog.publication_base_evidence_guard import (
        unsafe_independence_keys,
    )

    unsafe_new = unsafe_independence_keys(
        session,
        namespace,
        generation_id,
        {key for _, key in prepared_evidence.values()},
    )
    result = {}
    for field, draft in rows:
        if field not in fields:
            continue
        entry = entries.get(draft.catalog_id)
        if entry is None and draft.catalog_id not in complete_new:
            result[field.id] = "unknown"
            continue
        try:
            if field.field == "identifiers":
                decision = decisions.get((field.id, field.revision))
                parsed = _parse_json_field(field, CatalogIdentifierInput)
                if (
                    build is None
                    or build.state != "ready"
                    or decision is None
                    or len(parsed) != 1
                ):
                    raise ValueError("identifier_review_required")
                if any(
                    group_id and groups.get(group_id) != revision
                    for group_id, revision in (
                        (decision.provider_group_id, decision.provider_group_revision),
                        (decision.identity_group_id, decision.identity_group_revision),
                    )
                ):
                    raise ValueError("identifier_review_changed")
                proposed = parsed[0]
                if not public_label(proposed.context, allow_empty=True):
                    raise ValueError("identifier_context_not_public")
                existing = identifiers.get(entry.id, []) if entry is not None else []
                same = any(
                    canonical_provider(item.namespace)
                    == canonical_provider(proposed.namespace)
                    and item.value == proposed.value
                    and item.platform_key == proposed.platform_key
                    and item.context == proposed.context
                    for item in existing
                )
                result[field.id] = (
                    "unchanged"
                    if same
                    else "added" if len(existing) < 64 else "unknown"
                )
            else:
                prepared = prepared_evidence.get(field.id)
                if prepared is None:
                    raise ValueError("evidence_not_portable")
                item, independence = prepared
                if independence in unsafe_new:
                    raise ValueError("evidence_withdrawal_unknown")
                key = stable_evidence_key(namespace, item)
                existing_evidence = evidence.get(draft.catalog_id, [])
                match = next(
                    (row for row, _ in existing_evidence if row.evidence_key == key),
                    None,
                )
                if match is not None:
                    result[field.id] = (
                        "unchanged"
                        if match.state == CatalogCommunityEvidenceState.ACTIVE
                        else "unknown"
                    )
                    continue
                from handler.metadata_catalog.community_retractions import (
                    community_evidence_independence_key_for,
                )

                if any(
                    row.retracted_evidence_key == key
                    or community_evidence_independence_key_for(row, link)
                    == independence
                    for row, link in existing_evidence
                ):
                    raise ValueError("evidence_duplicate_or_withdrawn")
                result[field.id] = "added" if len(existing_evidence) < 64 else "unknown"
        except (KeyError, TypeError, ValueError):
            result[field.id] = "unknown"
    return result
