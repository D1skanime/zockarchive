"""Private catalog-draft curation and community-evidence withdrawal boundary."""

import json
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.metadata.learning.features import community_original_context
from handler.metadata_catalog.contribution_provider_projection import (
    replace_contribution_providers,
)
from handler.metadata_catalog.curation import (
    draft_to_export_entry,
)
from handler.metadata_catalog.exporter import CatalogExport, export_catalog
from handler.metadata_catalog.importer import entry_input_from_database
from handler.metadata_catalog.package import (
    is_private_filesystem_path,
    stable_evidence_key,
)
from handler.metadata_catalog.provider_namespaces import (
    normalize_catalog_provider_namespace,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogLinkState,
    CatalogLocalLink,
    CatalogRelease,
)
from models.metadata_catalog_editorial import CatalogCurationEvent
from models.metadata_learning import MetadataLearningEvent, MetadataLearningLink
from models.platform import Platform
from models.rom import Rom, RomComponent


def _portable_context_title(value: str) -> bool:
    """Keep local filenames and paths out of a portable curation proposal."""
    return (
        bool(value)
        and "/" not in value
        and "\\" not in value
        and not is_private_filesystem_path(value)
    )


def _draft_suggestion(
    field: str, value: str, provenance: dict[str, str]
) -> dict[str, object]:
    """Keep proposal transport aligned with the existing reviewed-field write."""
    return {
        "field": field,
        "locale": "",
        "value": value,
        "provenance": provenance,
    }


class MetadataCatalogCuration:
    """Keep private review state separate from catalog generation lifecycle state."""

    @begin_session
    def create_draft(
        self,
        *,
        namespace: str,
        rom_id: int | None,
        component_id: int | None,
        source_label: str,
        session: Session = None,
    ) -> CatalogCurationDraft:  # type: ignore
        """Create a private selection for one already inventoried target."""
        if (rom_id is None) == (component_id is None):
            raise ValueError("select exactly one ROM or component")
        if rom_id is not None and session.get(Rom, rom_id) is None:
            raise LookupError("ROM not found")
        if component_id is not None and session.get(RomComponent, component_id) is None:
            raise LookupError("component not found")
        target_filter = (
            CatalogCurationDraft.rom_id == rom_id
            if rom_id is not None
            else CatalogCurationDraft.component_id == component_id
        )
        draft = session.scalar(
            select(CatalogCurationDraft).where(
                CatalogCurationDraft.namespace == namespace,
                target_filter,
            )
        )
        if draft is not None:
            return draft
        link_target = (
            CatalogLocalLink.rom_id == rom_id
            if rom_id is not None
            else CatalogLocalLink.component_id == component_id
        )
        link = session.scalar(
            select(CatalogLocalLink).where(
                CatalogLocalLink.namespace == namespace,
                CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
                link_target,
            )
        )
        catalog_id = link.catalog_id if link is not None else str(uuid.uuid4())
        if (
            link is not None
            and session.scalar(
                select(CatalogCurationDraft.id).where(
                    CatalogCurationDraft.namespace == namespace,
                    CatalogCurationDraft.catalog_id == catalog_id,
                )
            )
            is not None
        ):
            raise ValueError("catalog_identity_already_has_draft")
        draft = CatalogCurationDraft(
            namespace=namespace,
            catalog_id=catalog_id,
            rom_id=rom_id,
            component_id=component_id,
            status="draft",
            source_label=source_label,
        )
        session.add(draft)
        session.flush()
        return draft

    @begin_session
    def write_draft_field(
        self,
        draft_id: int,
        *,
        field: str,
        locale: str,
        value: str,
        provenance: dict[str, str],
        rights_confirmed: bool,
        public_context_confirmed: bool = False,
        expected_revision: int | None = None,
        actor_id: int | None = None,
        session: Session = None,
    ) -> CatalogCurationDraft:  # type: ignore
        """Store provenance separately so a text edit cannot erase rights evidence."""
        if public_context_confirmed and field != "learning_evidence":
            raise ValueError("public_context_confirmation_only_for_evidence")
        draft = session.scalar(
            select(CatalogCurationDraft)
            .where(CatalogCurationDraft.id == draft_id)
            .with_for_update()
        )
        if draft is None:
            raise LookupError("catalog draft not found")
        field_filter = [
            CatalogCurationField.draft_id == draft_id,
            CatalogCurationField.field == field,
        ]
        if field != "title":
            field_filter.append(CatalogCurationField.locale == locale)
        existing = session.scalar(
            select(CatalogCurationField).where(*field_filter).with_for_update()
        )
        current_revision = existing.revision if existing else 0
        if (expected_revision is None and existing is not None) or (
            expected_revision is not None and expected_revision != current_revision
        ):
            raise ValueError("catalog_revision_changed")
        previous = {
            "previous_value": existing.value if existing else None,
            "previous_provenance": existing.provenance if existing else None,
            "previous_rights_confirmed": (
                existing.rights_confirmed if existing else None
            ),
            "previous_review_status": existing.review_status if existing else None,
            "previous_public_context_confirmed": (
                existing.public_context_confirmed if existing else None
            ),
        }
        if existing is None:
            existing = CatalogCurationField(
                draft_id=draft_id,
                field=field,
                locale="" if field == "title" else locale,
                value=value,
                provenance=provenance,
                rights_confirmed=rights_confirmed,
                public_context_confirmed=public_context_confirmed,
            )
            session.add(existing)
        else:
            if field == "title":
                existing.locale = ""
            existing.value = value
            existing.provenance = provenance
            existing.rights_confirmed = rights_confirmed
            existing.public_context_confirmed = public_context_confirmed
            existing.revision += 1
            if existing.review_status != "conflicted":
                existing.review_status = "draft"
        session.flush()
        from handler.metadata_catalog.editorial_namespace_revision import (
            bump_namespace_revision,
        )

        bump_namespace_revision(session, draft.namespace)
        replace_contribution_providers(session, existing)
        session.add(
            CatalogCurationEvent(
                field_id=existing.id,
                namespace=draft.namespace,
                catalog_id=draft.catalog_id,
                field_name=existing.field,
                locale=existing.locale,
                actor_id=actor_id,
                revision=existing.revision,
                action="created" if current_revision == 0 else "updated",
                **previous,
            )
        )
        session.flush()
        return draft

    @begin_session
    def get_draft(self, draft_id: int, *, session: Session = None) -> CatalogCurationDraft:  # type: ignore
        draft = session.get(CatalogCurationDraft, draft_id)
        if draft is None:
            raise LookupError("catalog draft not found")
        return draft

    @begin_session
    def count_exportable_fields(self, draft_id: int, *, session: Session = None) -> int:  # type: ignore
        reviewed_fields = session.scalars(
            select(CatalogCurationField).where(
                CatalogCurationField.draft_id == draft_id,
                CatalogCurationField.rights_confirmed.is_(True),
            )
        )
        from handler.metadata_catalog.curation import is_exportable_draft_field

        return sum(is_exportable_draft_field(field) for field in reviewed_fields)

    @begin_session
    def list_draft_fields(
        self, draft_id: int, *, session: Session = None
    ) -> list[CatalogCurationField]:  # type: ignore
        """Return an operator's private evidence so excluded fields stay visible."""
        if session.get(CatalogCurationDraft, draft_id) is None:
            raise LookupError("catalog draft not found")
        return list(
            session.scalars(
                select(CatalogCurationField)
                .where(CatalogCurationField.draft_id == draft_id)
                .order_by(CatalogCurationField.field, CatalogCurationField.locale)
            )
        )

    @begin_session
    def list_draft_proposals(
        self, draft_id: int, *, session: Session = None
    ) -> list[dict[str, object]]:  # type: ignore
        """Project confirmed local links into review-only, portable draft fields."""
        draft = session.get(CatalogCurationDraft, draft_id)
        if draft is None:
            raise LookupError("catalog draft not found")
        if draft.rom_id is None:
            return []
        rom = session.get(Rom, draft.rom_id)
        if rom is None:
            return []
        platform = session.get(Platform, rom.platform_id)
        if platform is None:
            return []
        rows = session.execute(
            select(MetadataLearningLink, MetadataLearningEvent)
            .join(
                MetadataLearningEvent,
                MetadataLearningLink.event_id == MetadataLearningEvent.id,
            )
            .where(
                MetadataLearningLink.is_active.is_(True),
                MetadataLearningEvent.is_active.is_(True),
                MetadataLearningEvent.rom_id == rom.id,
                MetadataLearningLink.platform_id == platform.id,
            )
            .order_by(MetadataLearningLink.provider, MetadataLearningLink.provider_id)
        )
        confirmed = []
        for link, event in rows:
            try:
                normalize_catalog_provider_namespace(link.provider)
            except ValueError:
                continue
            context_title = event.source_context.strip()
            if not _portable_context_title(context_title):
                continue
            confirmed.append((link, event, context_title))
        if not confirmed:
            return []
        title = rom.name.strip() if rom.name and rom.name.strip() else confirmed[0][2]
        if not _portable_context_title(title):
            title = confirmed[0][2]
        aliases = list(
            dict.fromkeys(
                context
                for _, _, context in confirmed
                if context.casefold() != title.casefold()
            )
        )
        provenance = {"source": "human-confirmed local metadata link"}
        suggestions: list[dict[str, object]] = [
            _draft_suggestion("title", title, provenance),
            _draft_suggestion("platform_key", platform.slug, provenance),
        ]
        if aliases:
            suggestions.append(
                _draft_suggestion("aliases", json.dumps(aliases), provenance)
            )
        identifiers = []
        evidence = []
        for link, _, context_title in confirmed:
            identifiers.append(
                {
                    "namespace": link.provider,
                    "value": link.provider_id,
                    "platform_key": platform.slug,
                    "context": "",
                }
            )
            evidence.append(
                {
                    "identity": {
                        "namespace": link.provider,
                        "value": link.provider_id,
                        "platform_key": platform.slug,
                    },
                    "provider": {"namespace": link.provider, "value": link.provider_id},
                    "original_context": community_original_context(context_title),
                    "aliases": aliases,
                    "provenance": {
                        "source_namespace": "za.operator",
                        "source_release": "operator-confirmed-link",
                        "review_reference": "human-reviewed-confirmation",
                    },
                    "revision": 0,
                    "state": "active",
                }
            )
        suggestions.extend(
            (
                _draft_suggestion("identifiers", json.dumps(identifiers), provenance),
                _draft_suggestion(
                    "learning_evidence", json.dumps(evidence), provenance
                ),
            )
        )
        return suggestions

    @begin_session
    def list_generation_community_evidence(
        self, generation_id: int, *, session: Session = None
    ) -> list[dict[str, object]]:  # type: ignore
        """Expose bounded active-generation evidence for deliberate withdrawal."""
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None:
            raise LookupError("catalog generation not found")
        rows = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityEvidence.identity_link_id
                == CatalogCommunityIdentityLink.id,
            )
            .where(CatalogCommunityEvidence.generation_id == generation_id)
            .order_by(CatalogCommunityEvidence.evidence_key)
        )
        return [
            {
                "evidence_key": evidence.evidence_key,
                "catalog_id": identity.catalog_id,
                "provider_namespace": evidence.provider_namespace,
                "provider_id": evidence.provider_id,
                "original_title": str(evidence.original_context.get("title", "")),
                "state": evidence.state.value,
                "withdrawn": evidence.state is CatalogCommunityEvidenceState.TOMBSTONED,
            }
            for evidence, identity in rows
        ]

    @begin_session
    def export_community_withdrawal(
        self, generation_id: int, evidence_key: str, *, session: Session = None
    ) -> CatalogExport:  # type: ignore
        """Create a local delta package that withdraws one reviewed evidence key."""
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None:
            raise LookupError("catalog generation not found")
        if generation.state is not CatalogGenerationState.ACTIVE:
            raise ValueError("only active generation evidence can be withdrawn")
        release = session.get(CatalogRelease, generation.release_id)
        assert release is not None
        row = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink, CatalogEntry)
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityEvidence.identity_link_id
                == CatalogCommunityIdentityLink.id,
            )
            .join(
                CatalogEntry,
                (CatalogEntry.generation_id == CatalogCommunityEvidence.generation_id)
                & (CatalogEntry.catalog_id == CatalogCommunityIdentityLink.catalog_id),
            )
            .where(
                CatalogCommunityEvidence.generation_id == generation_id,
                CatalogCommunityEvidence.evidence_key == evidence_key,
                CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.ACTIVE,
            )
        ).one_or_none()
        if row is None:
            raise LookupError("active community evidence not found")
        evidence, _identity, entry = row
        entry_input = entry_input_from_database(session, entry)
        withdrawal_items = []
        found = False
        for item in entry_input.learning_evidence:
            if stable_evidence_key(release.namespace, item) == evidence.evidence_key:
                withdrawal_items.append(
                    item.model_copy(
                        update={
                            "state": "tombstoned",
                            "retracted_evidence_key": evidence.evidence_key,
                        }
                    )
                )
                found = True
            else:
                withdrawal_items.append(item)
        if not found:
            raise ValueError("community evidence no longer matches its release")
        withdrawal_entry = entry_input.model_copy(
            update={"learning_evidence": withdrawal_items}
        )
        return export_catalog(
            namespace=release.namespace,
            release_id=f"local-withdrawal-{uuid.uuid4()}",
            release_sequence=release.release_sequence + 1,
            entries=[withdrawal_entry],
            schema_version="2",
            mode="delta",
            base_manifest_digest=generation.manifest_digest,
        )

    @begin_session
    def export_draft(
        self,
        draft_id: int,
        *,
        release_id: str,
        release_sequence: int,
        session: Session = None,
    ) -> CatalogExport:  # type: ignore
        """Build a deterministic local package from one rights-reviewed draft."""
        draft = session.get(CatalogCurationDraft, draft_id)
        if draft is None:
            raise LookupError("catalog draft not found")
        fields = list(
            session.scalars(
                select(CatalogCurationField)
                .where(CatalogCurationField.draft_id == draft_id)
                .order_by(CatalogCurationField.field, CatalogCurationField.locale)
            )
        )
        return export_catalog(
            namespace=draft.namespace,
            release_id=release_id,
            release_sequence=release_sequence,
            entries=[draft_to_export_entry(draft, fields)],
            schema_version="2",
        )
