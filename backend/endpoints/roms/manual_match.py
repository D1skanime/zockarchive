"""Post-persistence effects for manual metadata matches."""

from hashlib import sha256
from typing import Any

from handler.database import db_rom_handler
from handler.metadata import meta_playmatch_handler
from handler.metadata import rom_media as rm
from handler.metadata.manual_description_refresh import refresh_manual_descriptions
from logger.logger import log
from models.rom import Rom
from utils.background_tasks import fire_and_forget
from utils.database import safe_int

LEARNING_PROVIDER_FIELDS = (
    "igdb",
    "steam",
    "ss",
    "moby",
    "launchbox",
    "sgdb",
)


def capture_previous_metadata_assignments(rom: Rom) -> dict[str, tuple[str, str]]:
    """Snapshot existing provider assignments before a manual mutation."""
    title = rom.name or rom.fs_name_no_tags or rom.fs_name
    return {
        provider: (str(identifier), title)
        for provider in LEARNING_PROVIDER_FIELDS
        if (identifier := getattr(rom, f"{provider}_id", None)) is not None
    }


def _safe_int_or_none(value: Any) -> int | None:
    return None if value is None or value == "" else safe_int(value)


def _record_learning_confirmation(
    rom: Rom,
    form_data: Any,
    provided_fields: set[str],
    previous_assignments: dict[str, tuple[str, str]],
) -> None:
    """Record only operator-supplied provider links from immutable ROM context.

    Provider enrichment may supply display data while a match is being saved,
    but it cannot create learning evidence unless its ID was in the submitted
    form fields.
    """
    selected = tuple(
        (provider, _safe_int_or_none(getattr(form_data, f"{provider}_id")))
        for provider in LEARNING_PROVIDER_FIELDS
        if f"{provider}_id" in provided_fields
        and _safe_int_or_none(getattr(form_data, f"{provider}_id")) is not None
    )
    if not selected:
        return
    from handler.metadata.learning import (
        LearningEvidence,
        MetadataLearningRepository,
        extract_features,
        original_source_context,
    )

    # Retain the source filename, including its protected edition, region and
    # serial signals.  A provider title is never the source of a learning label.
    source = original_source_context(rom.fs_name, rom.fs_name_no_tags)
    repository = MetadataLearningRepository()
    for provider, target_id in selected:
        replaced = previous_assignments.get(provider)
        replaced_id, replaced_name = replaced if replaced else (None, None)
        is_replacement = replaced_id is not None and replaced_id != str(target_id)
        # A repeated save of the same confirmed relation must not manufacture
        # another example merely because the ROM update timestamp changed.
        evidence_key = sha256(
            f"{rom.id}:{rom.platform_id}:{source}:{provider}:{target_id}:{replaced_id}".encode()
        ).hexdigest()
        repository.record_confirmation(
            LearningEvidence(
                idempotency_key=evidence_key,
                platform_id=rom.platform_id,
                rom_id=rom.id,
                source_name=source,
                source_context=source,
                target_provider=provider,
                target_id=str(target_id),
                candidates={},
                features={
                    "chosen_features": extract_features(source, rom.name).as_dict(),
                    "selected_title": (rom.name or source)[:700],
                    **(
                        {
                            "replaced_features": extract_features(
                                source, replaced_name or source
                            ).as_dict()
                        }
                        if is_replacement
                        else {}
                    ),
                },
                replaced_provider=provider if is_replacement else None,
                replaced_id=replaced_id if is_replacement else None,
            )
        )


async def finalize_manual_match(
    rom: Rom,
    manual_igdb_media: dict[str, object] | None,
    provided_fields: set[str],
    form_data: Any,
    captured_locale: str,
    previous_assignments: dict[str, tuple[str, str]] | None = None,
    *,
    was_identified: bool = False,
) -> tuple[Rom, rm.ProviderMediaOperationError | None]:
    """Finish a manual match, preserving media errors until all side effects run.

    Description repair and the PlayMatch suggestion must run after a media
    publication failure because the metadata update itself has already persisted.
    """
    media_error: rm.ProviderMediaOperationError | None = None
    try:
        rom = await rm.publish_igdb(rom, manual_igdb_media)
    except rm.ProviderMediaOperationError as exc:
        media_error = exc

    if media_error is None and not was_identified and rom.is_identified:
        # `publish_igdb` has completed the existing admission path. Selection
        # reads that durable catalog only and does not request more media.
        initialized = db_rom_handler.initialize_owned_media_selection(rom.id)
        if initialized is not None:
            rom = initialized

    for provider in ("ss", "steam"):
        field = provider + "_id"
        if (
            field in provided_fields
            and getattr(rom, field)
            and _safe_int_or_none(getattr(form_data, field)) == getattr(rom, field)
        ):
            await refresh_manual_descriptions(
                rom, provider, captured_locale, rom.updated_at
            )
            refreshed_rom = db_rom_handler.get_rom(rom.id)
            if refreshed_rom is not None:
                rom = refreshed_rom

    # A provider-media failure deliberately returns a conflict to the caller.
    # The metadata update may remain available for repair, but it was not a
    # successful explicit confirmation and must never become learning evidence.
    if meta_playmatch_handler.is_manual_match(form_data.model_fields_set):
        if media_error is None:
            try:
                _record_learning_confirmation(
                    rom, form_data, provided_fields, previous_assignments or {}
                )
            except Exception:  # noqa: BLE001 - learning must not reject a saved match
                log.exception(
                    "Manual metadata learning confirmation could not be persisted"
                )
        fire_and_forget(meta_playmatch_handler.submit_manual_match_suggestion(rom))

    return rom, media_error
