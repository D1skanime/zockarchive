"""Identity lifecycle guards for ROM and ROM-file persistence."""

import secrets
from collections.abc import Mapping, Sequence

from sqlalchemy import event
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.engine import Engine

from models.rom._file import RomFile
from utils.rom_source_key import rom_source_key


def _assign_fresh_incarnation_token(_mapper, _connection, target) -> None:
    target.incarnation_token = secrets.token_hex(16)


def _reject_incarnation_token_update(_mapper, _connection, target) -> None:
    if sa_inspect(target).attrs.incarnation_token.history.has_changes():
        raise ValueError("incarnation token is immutable")


def _assign_rom_source_key(_mapper, _connection, target) -> None:
    target.fs_source_key = rom_source_key(target.fs_path, target.fs_name)


def _contains_incarnation_token(values: Mapping[object, object]) -> bool:
    return any(
        getattr(column, "key", column) == "incarnation_token" for column in values
    )


def _iter_parameter_mappings(value):
    if isinstance(value, Mapping):
        yield value
        return
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for item in value:
            yield from _iter_parameter_mappings(item)


def _is_catalog_update(statement) -> bool:
    from models.rom._aggregate import Rom

    if not getattr(statement, "is_update", False):
        return False
    table = getattr(statement, "table", None)
    if table is None:
        return False
    expected = {
        Rom.__table__.key: Rom.__table__,
        RomFile.__table__.key: RomFile.__table__,
    }.get(getattr(table, "key", None))
    if expected is None:
        return False
    return (
        table is expected
        or getattr(table, "original", None) is expected
        or getattr(table, "metadata", None) is expected.metadata
    )


def _reject_bulk_incarnation_token_update(
    _connection,
    statement,
    multiparams,
    params,
    _execution_options,
) -> None:
    if not _is_catalog_update(statement):
        return
    statement_values = getattr(statement, "_values", None)
    if isinstance(statement_values, Mapping) and _contains_incarnation_token(
        statement_values
    ):
        raise ValueError("incarnation token is immutable")
    if any(
        _contains_incarnation_token(mapping)
        for mapping in _iter_parameter_mappings((multiparams, params))
    ):
        raise ValueError("incarnation token is immutable")


def _require_bulk_source_key(_connection, statement, multiparams, params, _options):
    table = getattr(statement, "table", None)
    if (
        not getattr(statement, "is_update", False)
        or getattr(table, "key", None) != "roms"
    ):
        return
    values = getattr(statement, "_values", None)
    statement_keys = (
        {getattr(column, "key", column) for column in values}
        if isinstance(values, Mapping)
        else set()
    )
    mappings = list(_iter_parameter_mappings((multiparams, params))) or [{}]
    for mapping in mappings:
        keys = statement_keys | {getattr(column, "key", column) for column in mapping}
        source_changed = bool({"fs_path", "fs_name"} & keys)
        if source_changed != ("fs_source_key" in keys):
            raise ValueError("rom_source_key_must_match_identity")


def register_rom_identity_listeners(rom_model):
    """Enforce source and incarnation identity for mapped and bulk writes."""
    for catalog_model in (rom_model, RomFile):
        event.listen(catalog_model, "before_insert", _assign_fresh_incarnation_token)
        event.listen(catalog_model, "before_update", _reject_incarnation_token_update)
    event.listen(rom_model, "before_insert", _assign_rom_source_key)
    event.listen(rom_model, "before_update", _assign_rom_source_key)
    event.listen(Engine, "before_execute", _reject_bulk_incarnation_token_update)
    event.listen(Engine, "before_execute", _require_bulk_source_key)
