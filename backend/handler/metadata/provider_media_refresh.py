"""Admission and locked publication policy for retained provider media."""

from contextlib import nullcontext
from hashlib import sha256
from secrets import token_bytes
from typing import Callable, cast

import httpx
from fastapi import status

from handler.database import db_provider_media_inventory_handler, db_rom_handler
from handler.database.provider_media_inventory import (
    admit_provider_media_by_role,
    admit_provider_media_candidates,
)
from handler.database.provider_media_suppression import candidate_key
from handler.database.scan_write_fence import current_scan_write_context
from handler.filesystem import fs_resource_handler
from handler.filesystem.scan_media_publication import ScanMediaBatch
from handler.metadata.rom_media import (
    ProviderMediaCandidate,
    ProviderMediaFailure,
    ProviderMediaOperationError,
    ProviderMediaOutcome,
    _normalization_failure,
    discover_provider_media,
    persisted_provider_media,
    retain_igdb_media,
    retain_provider_media_inventory,
    retained_provider_media_inventories,
)
from models.rom import RomOwnedMediaRole
from utils.context import ctx_httpx_client

_MAX_PROVIDER_MEDIA_PER_ROLE = 10
_IMAGE_LIMIT = 10 * 1024 * 1024
_OUTCOME_NAMES = frozenset(
    {
        "added",
        "present",
        "suppressed",
        "duplicate",
        "missing_association",
        "provider_failure",
    }
)


def _candidate_choice(
    rom_id: int,
    role: RomOwnedMediaRole,
    key: tuple[str, str, RomOwnedMediaRole],
    seed: bytes,
    chooser: Callable[[tuple[str, str, RomOwnedMediaRole]], bytes] | None,
) -> bytes:
    """Return the seeded admission priority used by the inventory policy."""
    if chooser is not None:
        return chooser(key)
    provider, provider_media_id, _ = key
    return sha256(
        seed + f"{rom_id}:{role.value}:{provider}:{provider_media_id}".encode()
    ).digest()


def _provider_balanced_candidates(
    rom_id: int,
    role: RomOwnedMediaRole,
    candidates: list[ProviderMediaCandidate],
    keys: set[tuple[str, str, RomOwnedMediaRole]],
    seed: bytes,
    chooser: Callable[[tuple[str, str, RomOwnedMediaRole]], bytes] | None,
) -> list[ProviderMediaCandidate]:
    """Interleave seeded candidates so one provider cannot monopolize publication."""
    by_provider: dict[str, list[ProviderMediaCandidate]] = {}
    seen: set[tuple[str, str, RomOwnedMediaRole]] = set()
    for candidate in candidates:
        key = candidate_key(candidate)
        if key not in keys or key in seen:
            continue
        seen.add(key)
        by_provider.setdefault(candidate.provider, []).append(candidate)
    for provider_candidates in by_provider.values():
        provider_candidates.sort(
            key=lambda candidate: (
                _candidate_choice(
                    rom_id, role, candidate_key(candidate), seed, chooser
                ),
                candidate_key(candidate),
            )
        )
    ordered: list[ProviderMediaCandidate] = []
    while any(by_provider.values()):
        for provider in sorted(by_provider):
            if by_provider[provider]:
                ordered.append(by_provider[provider].pop(0))
    return ordered


def provider_media_outcome_counts(
    outcomes: list[ProviderMediaOutcome],
) -> dict[str, int]:
    """Return bounded scan-stat counters without retaining provider URLs or IDs."""
    counts: dict[str, int] = {}
    for outcome in outcomes:
        if outcome.outcome not in _OUTCOME_NAMES:
            continue
        key = f"provider_media_{outcome.outcome}"
        counts[key] = counts.get(key, 0) + outcome.count
    return counts


async def _download_provider_image(
    rom, candidate: ProviderMediaCandidate
) -> tuple[str, str]:
    client = ctx_httpx_client.get()
    try:
        async with client.stream("GET", candidate.url, timeout=30) as response:
            if response.status_code != status.HTTP_200_OK:
                raise ProviderMediaOperationError(
                    "download", "Provider media could not be downloaded"
                )
            chunks: list[bytes] = []
            total = 0
            async for chunk in response.aiter_bytes():
                total += len(chunk)
                if total > _IMAGE_LIMIT:
                    raise ProviderMediaOperationError(
                        "download", "Provider media exceeds the 10 MiB limit"
                    )
                chunks.append(chunk)
    except httpx.RequestError as exc:
        raise ProviderMediaOperationError(
            "download", "Provider media could not be downloaded"
        ) from exc
    try:
        return await fs_resource_handler.store_owned_media_image(
            rom, candidate.role, b"".join(chunks)
        )
    except (ValueError, OSError) as exc:
        raise ProviderMediaOperationError("storage", str(exc)) from exc


async def prepare_provider_media_refresh(rom, expected_version):
    """Persist the current explicit snapshots without retiring owned media."""
    inventories = retained_provider_media_inventories(rom)
    data: dict[str, object] = {"igdb_metadata": dict(rom.igdb_metadata or {})}
    if rom.igdb_id:
        from handler.metadata import meta_igdb_handler

        try:
            igdb_rom = await meta_igdb_handler.get_rom_by_id(rom, rom.igdb_id)
        except httpx.RequestError as exc:
            raise ProviderMediaOperationError(
                "lookup", "Provider catalog could not be retrieved"
            ) from exc
        if not igdb_rom.get("igdb_id"):
            raise ProviderMediaOperationError(
                "lookup", "Provider catalog was not found"
            )
        source = retain_igdb_media(data, igdb_rom)
        retain_provider_media_inventory(data, "igdb", source)
    if rom.sgdb_id:
        from handler.metadata import meta_sgdb_handler

        sgdb_rom = await meta_sgdb_handler.get_rom_by_id(rom.sgdb_id)
        sgdb_source = sgdb_rom.get("provider_media")
        if sgdb_rom.get("sgdb_id") and isinstance(sgdb_source, dict):
            retain_provider_media_inventory(
                data, "sgdb", cast(dict[str, object], sgdb_source)
            )
    if data["igdb_metadata"] == rom.igdb_metadata:
        return rom, inventories
    updated = db_rom_handler.update_rom(
        rom.id,
        {"igdb_metadata": data["igdb_metadata"]},
        expected_updated_at=expected_version,
    )
    if updated is None:
        raise ProviderMediaOperationError("publication", "Media catalog changed")
    return updated, retained_provider_media_inventories(updated)


async def refresh_provider_media_inventories(
    rom,
    expected_version,
    inventories: dict[str, dict[str, object]],
    *,
    selection_seed: bytes | None = None,
    chooser: Callable[[tuple[str, str, RomOwnedMediaRole]], bytes] | None = None,
):
    """Reconcile every retained actual-origin inventory without source ordering."""
    failures: list[ProviderMediaFailure] = []
    outcomes: list[ProviderMediaOutcome] = []
    candidates_by_provider: dict[str, list[ProviderMediaCandidate]] = {}
    candidates_by_role: dict[RomOwnedMediaRole, list[ProviderMediaCandidate]] = {}
    for provider, source in inventories.items():
        try:
            candidates, normalization_failures = discover_provider_media(
                provider, source
            )
        except ValueError:
            failures.extend(
                _normalization_failure(provider, role)
                for role in {
                    RomOwnedMediaRole.COVER,
                    RomOwnedMediaRole.SCREENSHOT,
                    RomOwnedMediaRole.ARTWORK,
                    RomOwnedMediaRole.LOGO,
                    RomOwnedMediaRole.HERO,
                }
            )
            continue
        candidates_by_provider[provider] = candidates
        failures.extend(normalization_failures)
        for candidate in candidates:
            candidates_by_role.setdefault(candidate.role, []).append(candidate)

    active_by_role = (
        db_provider_media_inventory_handler.get_active_provider_media_by_role(rom.id)
    )
    all_candidates = [
        candidate
        for candidates in candidates_by_provider.values()
        for candidate in candidates
    ]
    suppressed = db_rom_handler.get_provider_media_suppressions(rom.id, all_candidates)
    seed = selection_seed if selection_seed is not None else token_bytes(32)
    for role, candidates in candidates_by_role.items():
        active = active_by_role.get(role, {})
        admitted = admit_provider_media_candidates(
            rom.id,
            role,
            (candidate_key(candidate) for candidate in candidates),
            active,
            seed,
            chooser,
        )
        reusable = set(active).intersection(
            candidate_key(candidate) for candidate in candidates
        )
        for candidate in candidates:
            key = candidate_key(candidate)
            if key in suppressed:
                outcomes.append(
                    ProviderMediaOutcome(role, candidate.provider, "suppressed")
                )
            elif key in reusable:
                outcomes.append(
                    ProviderMediaOutcome(role, candidate.provider, "present")
                )
        eligible = {
            candidate_key(candidate)
            for candidate in candidates
            if candidate_key(candidate) not in suppressed
            and candidate_key(candidate) not in reusable
        }
        primary = _provider_balanced_candidates(
            rom.id, role, candidates, admitted & eligible, seed, chooser
        )
        # A failed selected publication may consume one successor. Keep this
        # bounded so malformed catalogs cannot turn one refresh into a bulk
        # downloader, while still allowing a free role to be filled.
        fallback = _provider_balanced_candidates(
            rom.id, role, candidates, eligible - admitted, seed, chooser
        )
        fallback_budget = max(0, _MAX_PROVIDER_MEDIA_PER_ROLE - len(active)) * 2
        while primary:
            candidate = primary.pop(0)
            key = candidate_key(candidate)
            before = (
                db_provider_media_inventory_handler.get_active_provider_media_by_role(
                    rom.id
                ).get(role, {})
            )
            if key in before:
                outcomes.append(
                    ProviderMediaOutcome(role, candidate.provider, "present")
                )
                continue
            if len(before) >= _MAX_PROVIDER_MEDIA_PER_ROLE:
                break
            rom, provider_failures = await refresh_provider_owned_media(
                rom, expected_version, candidate.provider, candidates=[candidate]
            )
            expected_version = rom.updated_at
            failures.extend(provider_failures)
            after = (
                db_provider_media_inventory_handler.get_active_provider_media_by_role(
                    rom.id
                ).get(role, {})
            )
            if key in after and key not in before:
                outcomes.append(ProviderMediaOutcome(role, candidate.provider, "added"))
                continue
            if key in after:
                outcomes.append(
                    ProviderMediaOutcome(role, candidate.provider, "present")
                )
                continue
            if not provider_failures:
                # Another writer used the free slot between the two locked
                # inventory reads. It was not published by this operation and
                # is neither an addition nor a provider failure.
                continue
            outcomes.append(
                ProviderMediaOutcome(role, candidate.provider, "provider_failure")
            )
            if fallback and fallback_budget:
                primary.append(fallback.pop(0))
                fallback_budget -= 1
    return rom, failures, outcomes


async def refresh_provider_owned_media(
    rom,
    expected_version,
    provider: str,
    source: dict[str, object] | None = None,
    *,
    candidates: list[ProviderMediaCandidate] | None = None,
):
    """Refresh retained provider images within their publication transaction."""
    if not isinstance(provider, str) or not provider:
        raise ValueError("Provider is required")
    source = source if source is not None else persisted_provider_media(rom, provider)
    failures: list[ProviderMediaFailure] = []
    try:
        if candidates is None:
            candidate_list, normalization_failures = discover_provider_media(
                provider, source
            )
            apply_role_admission = True
        else:
            candidate_list, normalization_failures = candidates, []
            apply_role_admission = False
    except ValueError as exc:
        raise ProviderMediaOperationError(
            "normalization", "Provider media catalog is invalid"
        ) from exc
    failures.extend(normalization_failures)
    suppressed = db_rom_handler.get_provider_media_suppressions(rom.id, candidate_list)
    active_by_role = (
        db_provider_media_inventory_handler.get_active_provider_media_by_role(rom.id)
    )
    if apply_role_admission:
        seed = token_bytes(32)
        approved = admit_provider_media_by_role(
            rom.id,
            (
                (candidate.role, candidate_key(candidate))
                for candidate in candidate_list
            ),
            active_by_role,
            seed,
        )
        candidate_list = [
            candidate
            for candidate in candidate_list
            if candidate_key(candidate) in approved
        ]
    for candidate in candidate_list:
        if candidate_key(candidate) in suppressed:
            continue
        active_by_role = (
            db_provider_media_inventory_handler.get_active_provider_media_by_role(
                rom.id
            )
        )
        locked_active = active_by_role.get(candidate.role, {})
        if candidate_key(candidate) in locked_active:
            continue
        if len(locked_active) >= _MAX_PROVIDER_MEDIA_PER_ROLE:
            continue
        path = None
        unit = None
        try:
            scope = (
                ScanMediaBatch(rom.id, rom.platform_id, fs_resource_handler.storage)
                if current_scan_write_context() is not None
                else nullcontext()
            )
            with scope as unit:
                try:
                    path, mime_type = await _download_provider_image(rom, candidate)
                except ProviderMediaOperationError:
                    raise
                except (ValueError, OSError) as exc:
                    raise ProviderMediaOperationError("download", str(exc)) from exc

                def reconcile(
                    session,
                    rom=rom,
                    expected_version=expected_version,
                    candidate=candidate,
                    mime_type=mime_type,
                    path=path,
                ):
                    kwargs = {"session": session} if session is not None else {}
                    locked_active = db_provider_media_inventory_handler.get_active_provider_media_by_role(
                        rom.id, **kwargs
                    ).get(
                        candidate.role, {}
                    )
                    if candidate_key(candidate) in locked_active:
                        raise ProviderMediaOperationError(
                            "publication", "Provider media was already published"
                        )
                    if len(locked_active) >= _MAX_PROVIDER_MEDIA_PER_ROLE:
                        raise ProviderMediaOperationError(
                            "publication", "Provider media role capacity reached"
                        )
                    applied = db_rom_handler.reconcile_provider_owned_media(
                        rom.id,
                        expected_version,
                        candidate.provider,
                        candidate.provider_media_id,
                        candidate.role,
                        candidate.display_label,
                        mime_type,
                        path,
                        **kwargs,
                    )
                    if applied is None:
                        raise ProviderMediaOperationError(
                            "publication", "Media catalog changed"
                        )
                    return applied

                applied = (
                    unit.publish_and_associate(reconcile) if unit else reconcile(None)
                )
                expected_version = applied.rom.updated_at
                rom = applied.rom
        except (ValueError, OSError) as exc:
            if path is not None and unit is None:
                await fs_resource_handler.remove_file(path)
            failures.append(
                ProviderMediaFailure(
                    candidate.provider_media_id,
                    candidate.role,
                    (
                        exc.stage
                        if isinstance(exc, ProviderMediaOperationError)
                        else "publication" if path is not None else "storage"
                    ),
                    str(exc),
                )
            )
    return rom, failures
