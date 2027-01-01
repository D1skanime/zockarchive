"""Coordinate a user-owned save/state file replacement with its DB row."""

from contextlib import asynccontextmanager

from sqlalchemy import event, select

from handler.database.base_handler import sync_session
from handler.database.catalog_platform_fence import lock_catalog_rom_platform
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.filesystem.gallery_upload_rollback import protect_gallery_upload
from handler.filesystem.owned_writer_domain import owned_writer_domain
from models.platform import Platform
from models.rom import Rom


def _asset_identity(asset):
    return (
        asset.rom_id,
        asset.retained_catalog_id,
        asset.user_id,
        asset.file_path,
        asset.file_name,
        asset.emulator,
        asset.updated_at,
    )


@asynccontextmanager
async def locked_owned_rom_upload(rom, storage, path):
    """Protect a new or existing ROM-owned file through its database commit."""
    with owned_writer_domain(), sync_session() as session:
        session.begin()
        if session.get_bind().dialect.name in {"postgresql", "mysql", "mariadb"}:
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        platform_id = lock_catalog_rom_platform(session, rom.id)
        if platform_id is None:
            raise CatalogFenceUnavailable("ROM disappeared before upload")
        current = session.execute(
            select(Rom.platform_id, Platform.slug, Platform.fs_slug)
            .join(Platform, Platform.id == Rom.platform_id)
            .where(Rom.id == rom.id)
            .with_for_update()
        ).one_or_none()
        expected = (rom.platform_id, rom.platform.slug, rom.platform.fs_slug)
        if current is None or tuple(current) != expected:
            raise CatalogFenceUnavailable("ROM platform changed before upload")
        with protect_gallery_upload(storage, path) as rollback:
            event.listen(
                session.connection(), "commit", lambda _: rollback.commit_started()
            )
            yield session, rollback
            session.commit()


@asynccontextmanager
async def locked_owned_asset_update(model, original, user_id, storage, path):
    """Hold owner locks and the owned-writer domain through file and commit.

    No supplied session is committed. A stale owner or path aborts before I/O.
    """
    expected = _asset_identity(original)
    if original.user_id != user_id:
        raise CatalogFenceUnavailable("Asset owner changed")
    columns = (
        model.rom_id,
        model.retained_catalog_id,
        model.user_id,
        model.file_path,
        model.file_name,
        model.emulator,
        model.updated_at,
    )
    query = select(*columns).where(model.id == original.id, model.user_id == user_id)
    with owned_writer_domain(), sync_session() as session:
        session.begin()
        if session.get_bind().dialect.name in {"postgresql", "mysql", "mariadb"}:
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        before = session.execute(query).one_or_none()
        if before is None or tuple(before) != expected:
            raise CatalogFenceUnavailable("Asset changed before write")
        if before.rom_id is not None:
            platform_id = lock_catalog_rom_platform(session, before.rom_id)
            current_platform = session.execute(
                select(Platform.slug, Platform.fs_slug)
                .where(Platform.id == platform_id)
                .with_for_update()
            ).one_or_none()
            if (
                original.rom is None
                or platform_id != original.rom.platform_id
                or current_platform is None
                or tuple(current_platform)
                != (original.rom.platform.slug, original.rom.platform.fs_slug)
            ):
                raise CatalogFenceUnavailable("Asset ROM changed before write")
        current = session.execute(query.with_for_update()).one_or_none()
        if current is None or tuple(current) != expected:
            raise CatalogFenceUnavailable("Asset changed during locking")
        with protect_gallery_upload(storage, path) as rollback:
            event.listen(
                session.connection(),
                "commit",
                lambda _connection: rollback.commit_started(),
            )
            yield session, rollback
            session.commit()


async def replace_synced_save(save, user_id, file_data, size, content_hash):
    """Publish a synced save and acknowledge its matching metadata atomically."""
    from endpoints.saves import (
        _resolve_save_file,
        _save_reference_handler,
        fs_resource_handler,
    )
    from handler.database import db_save_handler
    from handler.database.owned_asset_write_scope import require_private_asset_target
    from models.assets import Save

    with owned_writer_domain():
        try:
            handler, resolved = _resolve_save_file(save)
            path = resolved.relative_to(handler.base_path).as_posix()
        except FileNotFoundError:
            handler = _save_reference_handler(save)
            path = f"{save.file_path}/{save.file_name}"
        directory, filename = path.rsplit("/", 1)
        async with locked_owned_asset_update(
            Save, save, user_id, handler.storage, path
        ) as (session, rollback):
            if save.rom is not None and handler is fs_resource_handler:
                require_private_asset_target(
                    session,
                    Save,
                    save.rom,
                    user_id,
                    filename,
                    path,
                    fs_resource_handler.get_pc_save_file_path,
                )
            await handler.write_file(file=file_data, path=directory, filename=filename)
            rollback.published()
            db_save_handler.update_save(
                save.id,
                {"file_size_bytes": size, "content_hash": content_hash},
                session=session,
            )
