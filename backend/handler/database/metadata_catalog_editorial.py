"""Bounded editorial contribution reads for enabled catalog curation."""

import base64
import json
from datetime import datetime

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from decorators.database import begin_session
from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField
from models.metadata_catalog_provider_projection import (
    CatalogContributionProvider,
    CatalogContributionProviderBuild,
)
from models.platform import Platform
from models.rom import Rom, RomComponent


def contribution_query(*, namespace, field, locale, platform, provider, status, query):
    """Build the common filtered relation for pages and selection snapshots."""
    title = aliased(CatalogCurationField)
    clauses = [CatalogCurationDraft.namespace == namespace]
    if field:
        clauses.append(CatalogCurationField.field == field)
    if locale:
        clauses.append(CatalogCurationField.locale == locale)
    if status:
        clauses.append(CatalogCurationField.review_status == status)
    if platform:
        clauses.append(Platform.slug == platform)
    if provider:
        clauses.append(
            exists()
            .where(
                CatalogContributionProvider.field_id == CatalogCurationField.id,
                CatalogContributionProvider.provider == provider,
            )
            .correlate(CatalogCurationField)
        )
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append(
            or_(
                title.value.ilike(f"%{escaped}%", escape="\\"),
                CatalogCurationDraft.catalog_id == query,
            )
        )
    return (
        select(
            CatalogCurationField,
            CatalogCurationDraft.catalog_id,
            CatalogCurationDraft.source_label,
            title.value,
            Platform.slug,
        )
        .join(
            CatalogCurationDraft,
            CatalogCurationDraft.id == CatalogCurationField.draft_id,
        )
        .outerjoin(
            title,
            and_(
                title.draft_id == CatalogCurationDraft.id,
                title.field == "title",
                title.locale == "",
            ),
        )
        .outerjoin(RomComponent, RomComponent.id == CatalogCurationDraft.component_id)
        .outerjoin(
            Rom,
            Rom.id == func.coalesce(CatalogCurationDraft.rom_id, RomComponent.rom_id),
        )
        .outerjoin(Platform, Platform.id == Rom.platform_id)
        .where(*clauses)
    )


class MetadataCatalogEditorial:
    """Project persisted draft fields without provider or local learning mutation."""

    @begin_session
    def list_catalog_identity_history(
        self,
        namespace: str,
        catalog_id: str,
        after_id: int,
        limit: int,
        *,
        session: Session = None,
    ) -> dict:  # type: ignore
        """Page decision metadata independently of the draft field's lifetime."""
        from models.metadata_catalog_editorial import CatalogCurationEvent

        events = list(
            session.scalars(
                select(CatalogCurationEvent)
                .where(
                    CatalogCurationEvent.namespace == namespace,
                    CatalogCurationEvent.catalog_id == catalog_id,
                    CatalogCurationEvent.id > after_id,
                )
                .order_by(CatalogCurationEvent.id)
                .limit(limit + 1)
            )
        )
        more = len(events) > limit
        events = events[:limit]
        from handler.metadata_catalog.identifier_decision_history import (
            identifier_decisions_for_events,
        )

        identifier_decisions = identifier_decisions_for_events(session, events)
        return {
            "items": [
                {
                    "field_name": event.field_name,
                    "locale": event.locale,
                    "revision": event.revision,
                    "action": event.action,
                    "actor_id": event.actor_id,
                    "created_at": event.created_at,
                    "previous_review_status": event.previous_review_status,
                    "previous_public_context_confirmed": event.previous_public_context_confirmed,
                    "identifier_decision": identifier_decisions.get(
                        (event.field_id, event.revision)
                    ),
                    "reason": event.reason,
                }
                for event in events
            ],
            "next_after_id": events[-1].id if more else None,
        }

    @begin_session
    def list_catalog_contribution_history(
        self, field_id: int, after_revision: int, limit: int, *, session: Session = None
    ) -> dict:  # type: ignore
        """Page recorded decisions without exposing stored previous private values."""
        from models.metadata_catalog_editorial import CatalogCurationEvent

        if session.get(CatalogCurationField, field_id) is None:
            raise LookupError("contribution_not_found")
        events = list(
            session.scalars(
                select(CatalogCurationEvent)
                .where(
                    CatalogCurationEvent.field_id == field_id,
                    CatalogCurationEvent.revision > after_revision,
                )
                .order_by(CatalogCurationEvent.revision)
                .limit(limit + 1)
            )
        )
        more = len(events) > limit
        events = events[:limit]
        from handler.metadata_catalog.identifier_decision_history import (
            identifier_decisions_for_events,
        )

        identifier_decisions = identifier_decisions_for_events(session, events)
        return {
            "items": [
                {
                    "revision": event.revision,
                    "action": event.action,
                    "actor_id": event.actor_id,
                    "created_at": event.created_at,
                    "previous_review_status": event.previous_review_status,
                    "previous_public_context_confirmed": event.previous_public_context_confirmed,
                    "identifier_decision": identifier_decisions.get(
                        (event.field_id, event.revision)
                    ),
                    "reason": event.reason,
                }
                for event in events
            ],
            "next_after_revision": events[-1].revision if more else None,
        }

    @begin_session
    def list_catalog_contributions(
        self,
        *,
        namespace: str,
        field: str | None,
        locale: str | None,
        platform: str | None,
        provider: str | None,
        status: str | None,
        query: str | None,
        sort: str,
        cursor: str | None,
        limit: int,
        session: Session = None,
    ) -> dict:  # type: ignore
        if provider:
            build = session.get(CatalogContributionProviderBuild, namespace)
            if build is None or build.state != "ready":
                raise ValueError("contribution_provider_index_not_ready")
        filters = [
            namespace,
            field,
            locale,
            platform,
            provider,
            status,
            query,
            sort,
            limit,
        ]
        after_id = 0
        after_date = None
        if cursor:
            try:
                payload = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
                if not isinstance(payload, list) or len(payload) != 3:
                    raise ValueError("invalid_cursor")
                expected_filters, after_id, date_text = payload
                if (
                    expected_filters != filters
                    or not isinstance(after_id, int)
                    or after_id < 0
                ):
                    raise ValueError("changed_filters")
                if sort in {"oldest", "newest"}:
                    after_date = datetime.fromisoformat(date_text)
                elif date_text is not None:
                    raise ValueError("invalid_cursor")
            except (UnicodeError, TypeError, ValueError) as error:
                raise ValueError("invalid_or_stale_contribution_cursor") from error
        stmt = contribution_query(
            namespace=namespace,
            field=field,
            locale=locale,
            platform=platform,
            provider=provider,
            status=status,
            query=query,
        )
        if sort in {"oldest", "newest"}:
            descending = sort == "newest"
            if cursor and after_date is not None:
                date_cmp = (
                    CatalogCurationField.created_at < after_date
                    if descending
                    else CatalogCurationField.created_at > after_date
                )
                id_cmp = (
                    CatalogCurationField.id < after_id
                    if descending
                    else CatalogCurationField.id > after_id
                )
                stmt = stmt.where(
                    or_(
                        date_cmp,
                        and_(CatalogCurationField.created_at == after_date, id_cmp),
                    )
                )
            ordering = (
                (CatalogCurationField.created_at.desc(), CatalogCurationField.id.desc())
                if descending
                else (
                    CatalogCurationField.created_at.asc(),
                    CatalogCurationField.id.asc(),
                )
            )
            stmt = stmt.order_by(*ordering)
        else:
            descending = sort == "id_desc"
            if cursor:
                stmt = stmt.where(
                    CatalogCurationField.id < after_id
                    if descending
                    else CatalogCurationField.id > after_id
                )
            stmt = stmt.order_by(
                CatalogCurationField.id.desc()
                if descending
                else CatalogCurationField.id.asc()
            )
        stmt = stmt.limit(limit + 1)
        rows = list(session.execute(stmt))
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [
                {
                    "id": item.id,
                    "draft_id": item.draft_id,
                    "catalog_id": catalog_id,
                    "field": item.field,
                    "locale": item.locale,
                    "revision": item.revision,
                    "review_status": item.review_status,
                    "rights_confirmed": item.rights_confirmed,
                    "updated_at": item.updated_at,
                    "created_at": item.created_at,
                    "source_label": source_label,
                    "title": title_value,
                    "platform": platform_slug,
                }
                for item, catalog_id, source_label, title_value, platform_slug in rows
            ],
            "next_cursor": (
                base64.urlsafe_b64encode(
                    json.dumps(
                        [
                            filters,
                            rows[-1][0].id,
                            (
                                rows[-1][0].created_at.isoformat()
                                if sort in {"oldest", "newest"}
                                else None
                            ),
                        ]
                    ).encode("utf-8")
                ).decode("ascii")
                if more
                else None
            ),
        }

    @begin_session
    def review_catalog_contribution(
        self,
        *,
        field_id: int,
        expected_revision: int,
        action: str,
        actor_id: int,
        reason: str | None = None,
        identifier_review: dict | None = None,
        session: Session = None,
    ) -> dict:  # type: ignore
        """Apply one explicit review with an actor and optimistic revision guard."""
        from handler.metadata_catalog.contribution_conflicts import (
            record_contribution_conflict,
            resolve_contribution_conflict,
        )
        from handler.metadata_catalog.editorial_review import validate_approval
        from models.metadata_catalog_editorial import CatalogCurationEvent

        draft_id = session.scalar(
            select(CatalogCurationField.draft_id).where(
                CatalogCurationField.id == field_id
            )
        )
        if draft_id is None:
            raise LookupError("contribution_not_found")
        draft = session.scalar(
            select(CatalogCurationDraft)
            .where(CatalogCurationDraft.id == draft_id)
            .with_for_update()
        )
        if draft is None:
            raise LookupError("contribution_not_found")
        field = session.scalar(
            select(CatalogCurationField)
            .where(CatalogCurationField.id == field_id)
            .with_for_update()
        )
        if field is None:
            raise LookupError("contribution_not_found")
        if field.revision != expected_revision:
            raise ValueError("catalog_revision_changed")
        allowed = {
            "start_review": ({"draft", "revision_requested"}, "in_review"),
            "approve": ({"draft", "in_review", "revision_requested"}, "approved"),
            "request_changes": ({"draft", "in_review"}, "revision_requested"),
            "reject": ({"draft", "in_review", "revision_requested"}, "rejected"),
            "withdraw": ({"approved"}, "withdrawn"),
            "mark_conflict": (
                {"draft", "in_review", "revision_requested"},
                "conflicted",
            ),
            "resolve_conflict": ({"conflicted"}, "in_review"),
        }
        if action not in allowed or field.review_status not in allowed[action][0]:
            raise ValueError("invalid_review_transition")
        if field.draft_id != draft.id:
            raise LookupError("contribution_not_found")
        identifier_decision = None
        if identifier_review is not None and (
            action != "approve" or field.field != "identifiers"
        ):
            raise ValueError("unexpected_identifier_review")
        if action == "approve" and field.field == "identifiers":
            from handler.metadata_catalog.identifier_contribution_review import (
                identifier_check,
            )

            if (
                identifier_review is None
                or not identifier_review.get("rationale", "").strip()
            ):
                raise ValueError("identifier_individual_conflict_review_required")
            observed = identifier_check(session, draft, field, lock=True)
            provider_group, identity_group = observed["groups"]
            expected = (
                observed["generation_id"],
                provider_group["group_id"],
                provider_group["revision"],
                identity_group["group_id"],
                identity_group["revision"],
            )
            supplied = (
                identifier_review.get("generation_id"),
                identifier_review.get("provider_group_id"),
                identifier_review.get("provider_group_revision"),
                identifier_review.get("identity_group_id"),
                identifier_review.get("identity_group_revision"),
            )
            if expected != supplied:
                raise ValueError("identifier_review_changed")
            identifier_decision = identifier_review
        if action == "approve":
            validate_approval(
                draft, field, identifier_reviewed=identifier_decision is not None
            )
        if action in {"mark_conflict", "resolve_conflict"}:
            if reason is None or not reason.strip() or len(reason) > 1000:
                raise ValueError("contribution_conflict_reason_required")
            reason = reason.strip()
            if action == "mark_conflict":
                record_contribution_conflict(session, draft, field, reason)
            else:
                resolve_contribution_conflict(session, field.id)
        previous_status = field.review_status
        field.revision += 1
        field.review_status = allowed[action][1]
        if identifier_decision is not None:
            from models.metadata_catalog_identifier_review import (
                CatalogIdentifierContributionDecision,
            )

            session.add(
                CatalogIdentifierContributionDecision(
                    field_id=field.id,
                    generation_id=identifier_decision["generation_id"],
                    actor_id=actor_id,
                    revision=field.revision,
                    provider_group_id=identifier_decision["provider_group_id"],
                    provider_group_revision=identifier_decision[
                        "provider_group_revision"
                    ],
                    identity_group_id=identifier_decision["identity_group_id"],
                    identity_group_revision=identifier_decision[
                        "identity_group_revision"
                    ],
                    rationale=identifier_decision["rationale"].strip(),
                )
            )
        session.add(
            CatalogCurationEvent(
                field_id=field.id,
                namespace=draft.namespace,
                catalog_id=draft.catalog_id,
                field_name=field.field,
                locale=field.locale,
                actor_id=actor_id,
                revision=field.revision,
                action=action,
                previous_value=field.value,
                previous_provenance=field.provenance,
                previous_rights_confirmed=field.rights_confirmed,
                previous_public_context_confirmed=field.public_context_confirmed,
                previous_review_status=previous_status,
                reason=(
                    identifier_decision["rationale"].strip()
                    if identifier_decision is not None
                    else (
                        reason
                        if action in {"mark_conflict", "resolve_conflict"}
                        else None
                    )
                ),
            )
        )
        session.flush()
        from handler.metadata_catalog.editorial_namespace_revision import (
            bump_namespace_revision,
        )

        bump_namespace_revision(session, draft.namespace)
        return {
            "id": field.id,
            "revision": field.revision,
            "review_status": field.review_status,
        }
