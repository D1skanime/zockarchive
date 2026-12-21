"""Database boundary for catalog generations and explicit local activation."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.base_handler import DBBaseHandler
from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.curation import draft_to_export_entry
from handler.metadata_catalog.exporter import CatalogExport, export_catalog
from handler.metadata_catalog.importer import stage_package as stage_catalog_package
from handler.metadata_catalog.resolution import (
    ResolvedDescription,
    resolve_description,
    resolve_value,
)
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogIdentifier,
    CatalogLinkState,
    CatalogLocalizedText,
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


@dataclass(frozen=True)
class CatalogRomResolution:
    """Read-only effective catalog values guarded by the active link generation."""

    title: object | None
    title_source: str
    description: ResolvedDescription
    namespace: str | None
    catalog_id: str | None


def _provider_description_texts(rom: Rom) -> dict[str, str]:
    """Extract already stored provider variants without making provider requests."""
    values: dict[str, str] = {}
    for metadata in (rom.ss_metadata, rom.steam_metadata):
        variants = (
            metadata.get("text_variants") if isinstance(metadata, Mapping) else None
        )
        if not isinstance(variants, Mapping):
            continue
        for raw_locale, variant in variants.items():
            if not isinstance(raw_locale, str) or not isinstance(variant, Mapping):
                continue
            summary = variant.get("summary")
            try:
                locale = normalize_locale(raw_locale)
            except ValueError:
                continue
            if isinstance(summary, str) and summary.strip():
                values.setdefault(locale, summary)
    if isinstance(rom.summary, str) and rom.summary.strip():
        values.setdefault("en", rom.summary)
    return values


class DBMetadataCatalogHandler(DBBaseHandler):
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
        generation.state = CatalogGenerationState.ACTIVE
        session.flush()
        return generation

    @begin_session
    def rollback(self, generation_id: int, *, session: Session = None) -> CatalogGeneration:  # type: ignore
        """Rollback is explicit and may select only a previously verified release."""
        return self.activate(generation_id, session=session)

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
        """Resolve one ROM through its accepted link and the active generation only.

        The catalog is a read-only layer. Missing, retired, rejected, or tombstoned
        catalog data therefore falls through to the existing local/provider value.
        """
        locale = normalize_locale(requested_locale)
        link_and_entry = session.execute(
            select(CatalogLocalLink, CatalogEntry)
            .join(
                CatalogRelease,
                CatalogRelease.namespace == CatalogLocalLink.namespace,
            )
            .join(CatalogGeneration, CatalogGeneration.release_id == CatalogRelease.id)
            .join(
                CatalogEntry,
                (CatalogEntry.generation_id == CatalogGeneration.id)
                & (CatalogEntry.catalog_id == CatalogLocalLink.catalog_id),
            )
            .where(
                CatalogLocalLink.rom_id == rom.id,
                CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
                CatalogRelease.namespace == CatalogLocalLink.namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
            )
        ).first()
        local_metadata = (
            rom.manual_metadata if isinstance(rom.manual_metadata, Mapping) else {}
        )
        local_descriptions = local_metadata.get("descriptions")
        provider_texts = _provider_description_texts(rom)
        if link_and_entry is None:
            return CatalogRomResolution(
                title=resolve_value(
                    local_is_explicit=bool(local_metadata.get("name")),
                    local_value=rom.name,
                    catalog_value=None,
                    provider_value=rom.name,
                ),
                title_source="manual" if local_metadata.get("name") else "provider",
                description=resolve_description(
                    requested_locale=locale,
                    local_texts=(
                        local_descriptions
                        if isinstance(local_descriptions, Mapping)
                        else None
                    ),
                    catalog_texts=None,
                    provider_texts=provider_texts,
                    catalog_revision=None,
                ),
                namespace=None,
                catalog_id=None,
            )
        link, entry = link_and_entry
        texts = {
            text.locale: text.value
            for text in session.scalars(
                select(CatalogLocalizedText).where(
                    CatalogLocalizedText.entry_id == entry.id,
                    CatalogLocalizedText.field.in_(("description", "summary")),
                )
            )
        }
        return CatalogRomResolution(
            title=resolve_value(
                local_is_explicit=bool(local_metadata.get("name")),
                local_value=rom.name,
                catalog_value=entry.title,
                provider_value=rom.name,
            ),
            title_source="manual" if local_metadata.get("name") else "catalog",
            description=resolve_description(
                requested_locale=locale,
                local_texts=(
                    local_descriptions
                    if isinstance(local_descriptions, Mapping)
                    else None
                ),
                catalog_texts=texts,
                provider_texts=provider_texts,
                catalog_revision=entry.revision,
            ),
            namespace=link.namespace,
            catalog_id=link.catalog_id,
        )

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
        existing = session.scalar(
            select(CatalogCurationField).where(
                CatalogCurationField.draft_id == draft_id,
                CatalogCurationField.field == field,
                CatalogCurationField.locale == locale,
            )
        )
        if existing is None:
            existing = CatalogCurationField(
                draft_id=draft_id,
                field=field,
                locale=locale,
                value=value,
                provenance=provenance,
                rights_confirmed=rights_confirmed,
            )
            session.add(existing)
        else:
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
        return len(
            list(
                session.scalars(
                    select(CatalogCurationField).where(
                        CatalogCurationField.draft_id == draft_id,
                        CatalogCurationField.rights_confirmed.is_(True),
                    )
                )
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
