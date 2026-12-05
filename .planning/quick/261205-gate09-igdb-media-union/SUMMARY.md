# Gate 09 IGDB media union summary

## Outcome

Resolved the Gate 09 mypy failures caused by list invariance after adding the
legacy URL-or-native-ID provider-media response union.

## Implementation

The IGDB producer continues to create only native-ID media entries. Its lists
are explicitly viewed as the wider shared union only at the response metadata
boundary, so historical URL values remain readable without changing new
provider output.

## Verification

- `trunk fmt backend/handler/metadata/igdb_rom_builder.py`: passed.
- `trunk check --no-fix backend/handler/metadata/igdb_rom_builder.py
  backend/handler/metadata/igdb_contracts.py`: passed.

No tests were added or executed under the active pre-UAT gate policy.
