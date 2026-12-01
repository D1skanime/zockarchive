---
type: quick
status: complete
---

# Repair Phase 54 quality-gate line-limit failures (round 1 of 3)

## Scope

The quality gate flagged three files created by this session's Phase 54
continuation as new line-limit violations (limit 450): `_aggregate.py` (616),
`roms_media.py` (777), `roms_components.py` (792). The five other reported
files are pre-existing and unchanged by this session ("Bestand, nicht
gewachsen") and are out of scope here.

Split each flagged file further along real responsibility boundaries, not
by arbitrary line count. Preserve every method/class byte-for-byte (verify
with an AST diff against the pre-fix committed state), preserve the MRO
pattern already established for cross-mixin locking helpers
(`_get_locked_owned_media_rom` etc. stay on the concrete `DBRomsHandler`,
not in any mixin, because a class's own method always wins MRO lookup over
a mixin's `raise NotImplementedError` stub). No behavior change, no new
tests, no test suites started (per the human's standing 05.11.2026 decision
and this task's explicit instruction).

## Steps

1. `models/rom/_aggregate.py`: split `Rom`'s derived properties/validators/
   `__repr__` into a new `RomPropertiesMixin` in `_aggregate_properties.py`.
   Keep columns/relationships/table args and the event-listener/
   column_property wiring in `_aggregate.py`. Add `TYPE_CHECKING` attribute
   stubs to the mixin so mypy can check it without seeing the full `Rom`
   class.
2. `handler/database/roms_media.py`: split into `roms_media.py` (core:
   background audio, owned-media upload/provider-reconcile), `roms_media_
   placements.py` (gallery-surface placement + deletion), `roms_media_
   steam.py` (Steam inventory get/reconcile), `roms_media_cleanup.py`
   (locked reference reads + cleanup-intent lifecycle). Move
   `SteamOwnedMediaInventoryItem`/`ReconciledSteamOwnedMediaInventory` to
   `roms_media_steam.py` and update `roms_handler.py`'s re-export.
3. `handler/database/roms_components.py`: split into `roms_components.py`
   (core: metadata-candidate application, local media, `get_pc_component_
   by_id`), `roms_components_media.py` (owned-media CRUD), `roms_components_
   provider_media.py` (provider import + dedup reconciliation),
   `roms_components_notes.py` (notes). Move `_get_pc_dlc_component`'s real
   implementation onto `DBRomsHandler` itself (same MRO reason as the
   owned-media locking helpers); each new mixin gets a matching stub.
4. Wire all new mixins into `DBRomsHandler`'s base list in
   `roms_handler.py`; verify the two pre-existing locking helpers and the
   new `_get_pc_dlc_component` still resolve to the concrete class via
   `inspect.getsourcefile`.
5. `trunk check` on every touched file; AST-diff every moved method/class
   against the pre-fix committed version of each original file.

## Verification

Confirm `trunk check` is clean (no new issues) and that every method/class
body is byte-identical (via AST comparison) to the version committed before
this repair, except for the deliberate `@staticmethod` -> instance-method
changes on the three shared locking helpers (needed so their
`raise NotImplementedError` stubs type-check `self`) and added rationale
docstrings. Confirm via `inspect.getsourcefile` that
`_get_locked_owned_media_rom`, `_get_locked_local_background_audio_rom` and
`_get_pc_dlc_component` all resolve to `roms_handler.py`, not any mixin. Do
not run pytest or any test suite.
