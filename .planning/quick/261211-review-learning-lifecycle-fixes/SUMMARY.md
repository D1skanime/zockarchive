---
id: 261211-review-learning-lifecycle-fixes
status: complete
---

# Learning lifecycle review repair

`RomCoreMixin._get_locked_owned_media_rom` is static again, so all owned-media
mutation mixins call it without an implicit handler argument. The legacy
`normalize_catalog_logical_path` export is again available from
`handler.database.roms_handler`, preserving catalog removal and scan-finalizer
imports after the handler split. Exact learned links now compare the candidate
provider ID and durable link ID as strings, allowing deterministic scoped
reuse to select the `exact` learning level.

Focused Trunk formatting and checks passed for the three changed production
files, as did source compilation without importing runtime configuration. No
tests were added or run before Live-UAT. No architecture documentation update
was needed because this restores existing behavior and public compatibility
rather than changing a responsibility or API contract.
