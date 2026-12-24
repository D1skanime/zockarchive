"""Database boundary for catalog generations and explicit local activation."""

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
from handler.metadata_catalog.importer import stage_package as stage_catalog_package
from handler.metadata_catalog.rom_resolution import (
    CatalogRomLinkStatus,
    CatalogRomResolution,
    get_rom_link_status,
    resolve_rom_metadata,
)
from models.metadata_catalog import (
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
