"""Explicit individual review of one proposed provider identifier."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.curation import _parse_json_field
from handler.metadata_catalog.identity_conflict_projection import _key
from handler.metadata_catalog.package import (
    CatalogIdentifierInput,
    is_private_filesystem_path,
)
from handler.metadata_catalog.publication_provenance import public_label
from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField
from models.metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictGroup,
    CatalogIdentityConflictMember,
)


def identifier_check(
    session: Session,
    draft: CatalogCurationDraft,
    field: CatalogCurationField,
    *,
    lock: bool = False
) -> dict:
    if field.field != "identifiers":
        raise ValueError("identifier_contribution_required")
    values = _parse_json_field(field, CatalogIdentifierInput)
    if len(values) != 1:
        raise ValueError("identifier_review_requires_one_id")
    identifier = values[0]
    namespace = canonical_provider(identifier.namespace)
    if (
        namespace is None
        or not public_label(identifier.context, allow_empty=True)
        or any(
            is_private_filesystem_path(value)
            for value in (
                identifier.namespace,
                identifier.value,
                identifier.platform_key or "",
                identifier.context,
            )
        )
    ):
        raise ValueError("invalid_public_identifier")
    generation = _active_generation(session, draft.namespace, lock=lock)
    if generation is None:
        raise ValueError("catalog_generation_not_found")
    build = session.get(CatalogIdentityConflictBuild, generation.id)
    if build is None or build.state != "ready":
        raise ValueError("identity_conflict_index_not_ready")
    parts = (
        (
            "provider_collision",
            _key(
                "provider_collision",
                namespace,
                identifier.value,
                identifier.platform_key,
            ),
        ),
        (
            "identity_multiplicity",
            _key(
                "identity_multiplicity",
                draft.catalog_id,
                namespace,
                identifier.platform_key,
            ),
        ),
    )
    group_keys = [key for _, key in parts]
    statement = select(CatalogIdentityConflictGroup).where(
        CatalogIdentityConflictGroup.generation_id == generation.id,
        CatalogIdentityConflictGroup.group_key.in_(group_keys),
    )
    if lock:
        statement = statement.with_for_update()
    groups = {group.group_key: group for group in session.scalars(statement)}
    results = []
    for kind, group_key in parts:
        group = groups.get(group_key)
        members = []
        if group is not None:
            members = list(
                session.scalars(
                    select(CatalogIdentityConflictMember)
                    .where(CatalogIdentityConflictMember.group_id == group.id)
                    .order_by(CatalogIdentityConflictMember.member_key)
                    .limit(11)
                )
            )
        relevant = [
            m
            for m in members
            if (
                m.catalog_id != draft.catalog_id
                if kind == "provider_collision"
                else m.provider_value != identifier.value
            )
        ]
        # A full group may contain relevant members beyond the bounded sample.
        has_more = len(members) > 10
        conflict = bool(relevant) or has_more
        results.append(
            {
                "kind": kind,
                "group_id": group.id if group else None,
                "revision": group.revision if group else None,
                "member_count": group.member_count if group else 0,
                "conflict": conflict,
                "has_more": has_more,
                "members": [
                    {"catalog_id": m.catalog_id, "provider_value": m.provider_value}
                    for m in members[:10]
                ],
            }
        )
    return {
        "generation_id": generation.id,
        "field_revision": field.revision,
        "provider": namespace,
        "provider_value": identifier.value,
        "platform": identifier.platform_key,
        "context": identifier.context,
        "groups": results,
    }


def identifier_member_page(
    session: Session,
    draft: CatalogCurationDraft,
    field: CatalogCurationField,
    *,
    kind: str,
    generation_id: int,
    field_revision: int,
    after: str | None,
    limit: int
) -> dict:
    """Page only members of this field's current, generation-bound candidate."""
    check = identifier_check(session, draft, field)
    if (
        check["generation_id"] != generation_id
        or check["field_revision"] != field_revision
    ):
        raise ValueError("identifier_review_changed")
    group = next((item for item in check["groups"] if item["kind"] == kind), None)
    if group is None:
        raise ValueError("invalid_identifier_group_kind")
    if group["group_id"] is None:
        return {"items": [], "next_after": None}
    query = select(CatalogIdentityConflictMember).where(
        CatalogIdentityConflictMember.group_id == group["group_id"]
    )
    if after:
        query = query.where(CatalogIdentityConflictMember.member_key > after)
    members = list(
        session.scalars(
            query.order_by(CatalogIdentityConflictMember.member_key).limit(limit + 1)
        )
    )
    more = len(members) > limit
    members = members[:limit]
    return {
        "items": [
            {"catalog_id": member.catalog_id, "provider_value": member.provider_value}
            for member in members
        ],
        "next_after": members[-1].member_key if more else None,
    }
