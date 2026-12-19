# Plan 77-05 Summary

## Delivered

- Connected the download dialog to the scan-persisted selection projection via
  a narrow local TypeScript bridge until generated API types are refreshed.
- Shows only present prepared groups, collapsed by default, with group totals,
  per-file size, independent member selection and indeterminate group state.
- Defaults ready main-game entries only, leaves add-ons unselected, and never
  forces installer companions. Only ready selected member IDs reach manifest
  creation.
- Keeps explicit individual downloads visible, exposes preparation/unavailable
  states without synthetic progress, and surfaces structure-bound guidance.
- Added translated labels for expansion and artbook/extra groups in every
  supported locale.

## Verification

- `python3 src/locales/check_i18n_locales.py`: passed.
- `python3 src/locales/check_i18n_sorted.py`: passed.
- `npm run build`: passed, with pre-existing CSS and dependency warnings.
- `npm run typecheck`: blocked by parallel API-contract changes: the generated
  client references missing `DownloadCategory` and existing test fixtures lack
  the concurrently-required `download_category` field.
- No tests, browser automation, Docker, or external services were used.
