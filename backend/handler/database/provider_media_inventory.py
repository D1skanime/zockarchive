"""Read reusable active provider-owned media for one ROM refresh."""

from collections.abc import Iterable
from hashlib import sha256
from typing import Callable, Protocol

from sqlalchemy import select

from decorators.database import begin_session
from models.rom import (
    RomOwnedMedia,
    RomOwnedMediaOrigin,
    RomOwnedMediaRole,
    RomOwnedMediaState,
)


class ProviderMediaCandidate(Protocol):
    """The stable provider identity used by the owned-media publisher."""

    provider: str
    provider_media_id: str
    role: RomOwnedMediaRole


def admit_provider_media_candidates(
    rom_id: int,
    role: RomOwnedMediaRole,
    candidates: Iterable[tuple[str, str, RomOwnedMediaRole]],
    active: dict[tuple[str, str, RomOwnedMediaRole], RomOwnedMedia],
    seed: bytes,
    chooser: Callable[[tuple[str, str, RomOwnedMediaRole]], bytes] | None = None,
) -> set[tuple[str, str, RomOwnedMediaRole]]:
    """Choose unseen candidates after retained active rows consume role capacity."""
    capacity = 10 - len(active)
    if capacity <= 0:
        return set()
    unseen = set(candidates) - set(active)

    def choice(key: tuple[str, str, RomOwnedMediaRole]) -> bytes:
        if chooser is not None:
            return chooser(key)
        provider, provider_media_id, _ = key
        return sha256(
            seed + f"{rom_id}:{role.value}:{provider}:{provider_media_id}".encode()
        ).digest()

    return set(sorted(unseen, key=lambda key: (choice(key), key))[:capacity])


def admit_provider_media_by_role(
    rom_id: int,
    candidates: Iterable[tuple[RomOwnedMediaRole, tuple[str, str, RomOwnedMediaRole]]],
    active_by_role: dict[
        RomOwnedMediaRole,
        dict[tuple[str, str, RomOwnedMediaRole], RomOwnedMedia],
    ],
    seed: bytes,
) -> set[tuple[str, str, RomOwnedMediaRole]]:
    """Keep active identities and admit only available role capacity."""
    approved: set[tuple[str, str, RomOwnedMediaRole]] = set()
    candidates_by_role: dict[
        RomOwnedMediaRole, list[tuple[str, str, RomOwnedMediaRole]]
    ] = {}
    for role, key in candidates:
        candidates_by_role.setdefault(role, []).append(key)
    for role, role_candidates in candidates_by_role.items():
        active = active_by_role.get(role, {})
        approved.update(active)
        approved.update(
            admit_provider_media_candidates(rom_id, role, role_candidates, active, seed)
        )
    return approved


class DBProviderMediaInventoryHandler:
    """Find active, reusable provider files without owning publication policy."""

    @begin_session
    def get_active_provider_media(
        self, rom_id: int, candidates: Iterable[ProviderMediaCandidate], *, session=None
    ) -> dict[tuple[str, str, RomOwnedMediaRole], RomOwnedMedia]:
        """Return active provider rows whose persisted path is reusable."""
        keys = {
            (candidate.provider, candidate.provider_media_id, candidate.role)
            for candidate in candidates
        }
        if not keys:
            return {}
        providers = {provider for provider, _, _ in keys}
        identities = {identity for _, identity, _ in keys}
        rows = session.scalars(
            select(RomOwnedMedia).where(
                RomOwnedMedia.rom_id == rom_id,
                RomOwnedMedia.origin == RomOwnedMediaOrigin.PROVIDER,
                RomOwnedMedia.state == RomOwnedMediaState.ACTIVE,
                RomOwnedMedia.provider.in_(providers),
                RomOwnedMedia.provider_media_id.in_(identities),
                RomOwnedMedia.owned_path.is_not(None),
                RomOwnedMedia.owned_path != "",
            )
        )
        return {
            (media.provider, media.provider_media_id, media.role): media
            for media in rows
            if (media.provider, media.provider_media_id, media.role) in keys
            and media.provider is not None
            and media.provider_media_id is not None
        }

    @begin_session
    def get_active_provider_media_by_role(
        self, rom_id: int, *, session=None
    ) -> dict[
        RomOwnedMediaRole, dict[tuple[str, str, RomOwnedMediaRole], RomOwnedMedia]
    ]:
        """Return every active provider row, including retained snapshot-external rows."""
        rows = session.scalars(
            select(RomOwnedMedia).where(
                RomOwnedMedia.rom_id == rom_id,
                RomOwnedMedia.origin == RomOwnedMediaOrigin.PROVIDER,
                RomOwnedMedia.state == RomOwnedMediaState.ACTIVE,
            )
        )
        by_role: dict[
            RomOwnedMediaRole,
            dict[tuple[str, str, RomOwnedMediaRole], RomOwnedMedia],
        ] = {}
        for media in rows:
            key = (
                media.provider or "",
                media.provider_media_id or f"retained:{media.id}",
                media.role,
            )
            by_role.setdefault(media.role, {})[key] = media
        return by_role
