---
status: complete
phase: 93
plan: quick-261230-wmp
---
# Platform folder picker

The scan panel browses direct folders in bounded pages within the selected mapping and binds the chosen relative path to inventory and scan. Listing errors block the inventory until retry. Platform and scope changes clear the prior inventory. Stale browse results are ignored and returned child paths are validated. File path entry and explicit platform root selection remain available.

## Verification

- `npm run typecheck`: passed after adding the story composition record.
- `npm run build`: passed, with existing Vite CSS and dependency warnings.
- Locale parity and sorting: passed.
- Trunk formatting of changed Vue and Storybook files: passed.
- No browser, NAS, new tests, scan, or provider calls. Dev preview is pending human UAT.

## Limitations

New strings have German and English translations; other locales use English placeholders pending translation. Storage browsing uses the existing admin-protected read-only endpoint.
