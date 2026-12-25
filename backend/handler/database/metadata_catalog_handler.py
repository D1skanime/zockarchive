"""Database boundary for catalog generations and explicit local activation."""

import json
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.base_handler import DBBaseHandler
from handler.database.metadata_catalog_component_links import (
    link_scanned_component_if_unique,
)
from handler.database.metadata_catalog_component_projection import (
    MetadataCatalogComponentProjection,
)
from handler.metadata_catalog.curation import (
    draft_to_export_entry,
    is_portable_draft_field,
)
from handler.metadata_catalog.exporter import CatalogExport, export_catalog
from handler.metadata_catalog.importer import (
    entry_input_from_database,
)
from handler.metadata_catalog.importer import stage_package as stage_catalog_package
from handler.metadata_catalog.package import (
    is_private_filesystem_path,
    stable_evidence_key,
)
from handler.metadata_catalog.provider_namespaces import (
    normalize_catalog_provider_namespace,
)
from handler.metadata_catalog.rom_resolution import (
    CatalogRomLinkStatus,
    CatalogRomResolution,
    get_rom_link_status,
    resolve_rom_metadata,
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
    CatalogIdentifier,
    CatalogLinkState,
    CatalogLocalLink,
    CatalogRelease,
    CatalogTrustLevel,
)
from models.metadata_learning import MetadataLearningEvent, MetadataLearningLink
from models.platform import Platform
from models.rom import Rom, RomComponent

ROM_IDENTIFIER_COLUMNS = {
    "igdb": "igdb_id",
    "screenscraper": "ss_id",
    "moby": "moby_id",
    "steam": "steam_id",
    "thegamesdb": "tgdb_id",
    "retroachievements": "ra_id",
    "launchbox": "launchbox_id",
    "hasheous": "hasheous_id",
}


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


class DBMetadataCatalogHandler(MetadataCatalogComponentProjection, DBBaseHandler):
    """Expose only generation state, never package paths or raw catalog bytes."""

    @begin_session
    def list_generations(self, *, session: Session = None) -> list[CatalogGeneration]:  # type: ignore
        return list(
            session.scalars(
                select(CatalogGeneration)
                .order_by(CatalogGeneration.id.desc())
                .limit(100)
            )
        )

    @begin_session
    def get_release(self, release_id: int, *, session: Session = None) -> CatalogRelease:  # type: ignore
        release = session.get(CatalogRelease, release_id)
        if release is None:
            raise LookupError("catalog release not found")
        return release

    @begin_session
    def activate(self, generation_id: int, *, session: Session = None) -> CatalogGeneration:  # type: ignore
        generation = session.scalar(
            select(CatalogGeneration)
            .where(CatalogGeneration.id == generation_id)
            .with_for_update()
        )
        if generation is None:
            raise LookupError("catalog generation not found")
        if generation.state not in {
            CatalogGenerationState.VERIFIED,
            CatalogGenerationState.ACTIVE,
        }:
            raise ValueError("catalog generation is not verified")
        return self._select_active_generation(session, generation)

    @begin_session
    def rollback(self, generation_id: int, *, session: Session = None) -> CatalogGeneration:  # type: ignore
        """Rollback is explicit and may select only a previously verified release."""
        generation = session.scalar(
            select(CatalogGeneration)
            .where(CatalogGeneration.id == generation_id)
            .with_for_update()
        )
        if generation is None:
            raise LookupError("catalog generation not found")
        if generation.state is not CatalogGenerationState.RETIRED:
            raise ValueError("only a retired catalog generation can be rolled back")
        entry_count = session.scalar(
            select(func.count(CatalogEntry.id)).where(
                CatalogEntry.generation_id == generation.id
            )
        )
        if entry_count != generation.entry_count:
            raise ValueError("retired catalog generation is incomplete")
        return self._select_active_generation(session, generation)

    @staticmethod
    def _select_active_generation(
        session: Session, generation: CatalogGeneration
    ) -> CatalogGeneration:
        """Switch only between complete local projections in one namespace."""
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
        session.flush()
        return generation

    @begin_session
    def link_scanned_rom_if_unique(
        self,
        rom_id: int,
        platform_slug: str,
        *,
        session: Session = None,
    ) -> CatalogLocalLink | None:  # type: ignore
        """Link only an unambiguously identified existing ROM, never by title."""
        rom = session.get(Rom, rom_id)
        if rom is None:
            return None
        existing = session.scalar(
            select(CatalogLocalLink).where(CatalogLocalLink.rom_id == rom_id)
        )
        if existing is not None:
            return existing
        candidates: set[tuple[str, str]] = set()
        for identifier_namespace, attribute in ROM_IDENTIFIER_COLUMNS.items():
            value = getattr(rom, attribute, None)
            if value is None:
                continue
            rows = session.execute(
                select(CatalogRelease.namespace, CatalogEntry.catalog_id)
                .join(
                    CatalogGeneration,
                    CatalogEntry.generation_id == CatalogGeneration.id,
                )
                .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
                .join(CatalogIdentifier, CatalogIdentifier.entry_id == CatalogEntry.id)
                .where(
                    CatalogGeneration.state == CatalogGenerationState.ACTIVE,
                    CatalogEntry.state == "active",
                    CatalogIdentifier.namespace == identifier_namespace,
                    CatalogIdentifier.value == str(value),
                    CatalogIdentifier.platform_key == platform_slug,
                )
                .limit(2)
            )
            candidates.update(rows)
            if len(candidates) > 1:
                return None
        if len(candidates) != 1:
            return None
        namespace, catalog_id = candidates.pop()
        link = CatalogLocalLink(
            namespace=namespace,
            catalog_id=catalog_id,
            rom_id=rom_id,
            state=CatalogLinkState.ACCEPTED,
            source="catalog-scan",
        )
        session.add(link)
        session.flush()
        return link

    @begin_session
    def link_scanned_component_if_unique(
        self,
        component_id: int,
        platform_slug: str,
        *,
        session: Session = None,
    ) -> CatalogLocalLink | None:  # type: ignore
        return link_scanned_component_if_unique(session, component_id, platform_slug)

    @begin_session
    def decide_local_link(
        self,
        *,
        namespace: str,
        catalog_id: str,
        rom_id: int | None,
        component_id: int | None,
        state: CatalogLinkState,
        session: Session = None,
    ) -> CatalogLocalLink:  # type: ignore
        """Persist an explicit acceptance, rejection, or inactive association."""
        if (rom_id is None) == (component_id is None):
            raise ValueError("select exactly one ROM or component")
        if rom_id is not None and session.get(Rom, rom_id) is None:
            raise LookupError("ROM not found")
        if component_id is not None and session.get(RomComponent, component_id) is None:
            raise LookupError("component not found")
        catalog_exists = session.scalar(
            select(CatalogEntry.id)
            .join(CatalogGeneration, CatalogEntry.generation_id == CatalogGeneration.id)
            .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogEntry.catalog_id == catalog_id,
            )
            .limit(1)
        )
        if catalog_exists is None:
            raise LookupError("catalog identity not found")
        existing = session.scalar(
            select(CatalogLocalLink).where(
                CatalogLocalLink.rom_id == rom_id
                if rom_id is not None
                else CatalogLocalLink.component_id == component_id
            )
        )
        if existing is None:
            existing = CatalogLocalLink(
                namespace=namespace,
                catalog_id=catalog_id,
                rom_id=rom_id,
                component_id=component_id,
                state=state,
                source="manual",
            )
            session.add(existing)
        else:
            existing.namespace = namespace
            existing.catalog_id = catalog_id
            existing.state = state
            existing.source = "manual"
        session.flush()
        return existing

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
        draft = CatalogCurationDraft(
            namespace=namespace,
            catalog_id=str(uuid.uuid4()),
            rom_id=rom_id,
            component_id=component_id,
            status="draft",
            source_label=source_label,
        )
        session.add(draft)
        session.flush()
        return draft

    @begin_session
    def resolve_rom_metadata(
        self,
        rom: Rom,
        *,
        requested_locale: str,
        session: Session = None,
    ) -> CatalogRomResolution:  # type: ignore
        return resolve_rom_metadata(session, rom, requested_locale=requested_locale)

    @begin_session
    def get_rom_link_status(
        self, rom: Rom, *, session: Session = None
    ) -> CatalogRomLinkStatus | None:  # type: ignore
        """Expose the deliberate local decision for the ROM detail surface."""
        return get_rom_link_status(session, rom)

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
        session: Session = None,
    ) -> CatalogCurationDraft:  # type: ignore
        """Store provenance separately so a text edit cannot erase rights evidence."""
        draft = session.get(CatalogCurationDraft, draft_id)
        if draft is None:
            raise LookupError("catalog draft not found")
        field_filter = [
            CatalogCurationField.draft_id == draft_id,
            CatalogCurationField.field == field,
        ]
        if field != "title":
            field_filter.append(CatalogCurationField.locale == locale)
        existing = session.scalar(select(CatalogCurationField).where(*field_filter))
        if existing is None:
            existing = CatalogCurationField(
                draft_id=draft_id,
                field=field,
                locale="" if field == "title" else locale,
                value=value,
                provenance=provenance,
                rights_confirmed=rights_confirmed,
            )
            session.add(existing)
        else:
            if field == "title":
                existing.locale = ""
            existing.value = value
            existing.provenance = provenance
            existing.rights_confirmed = rights_confirmed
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
        return sum(is_portable_draft_field(field) for field in reviewed_fields)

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
                    "original_context": {"title": context_title},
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
        evidence, identity, entry = row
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

    @begin_session
    def stage_package(
        self,
        *,
        manifest: bytes,
        shards: dict[str, bytes],
        source_label: str,
        trust_level: CatalogTrustLevel,
        signature: str | None,
        trusted_public_key: str | None,
        session: Session = None,
    ) -> CatalogGeneration:  # type: ignore
        """Persist a fully validated package as inactive local state."""
        return stage_catalog_package(
            session,
            manifest_raw=manifest,
            shard_files=shards,
            source_label=source_label,
            trust_level=trust_level,
            signature_b64=signature,
            trusted_public_key_b64=trusted_public_key,
        )
