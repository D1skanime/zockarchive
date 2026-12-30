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

## Isolated scope and reset evidence

At commit e195ba77f, the actual `useScanFolderReview` composable was run in a temporary Node probe with a mocked inventory API. A binding for `DE - Version` produced that exact API request parameter. Changing mapping while a request was pending cleared the inventory and candidates; the late response did not restore them. Probe: `$TMPDIR/za-picker-composable-probe.cjs`.

A separate temporary SQLite probe ran the existing inventory and preview implementation against two invented directory trees, `DE - Version` and `Japan - Version`. Inventory scoped to the former completed with one candidate under `DE - Version/` and no sibling candidate. Database and directory access were isolated substitutes, and mapping access was mocked. Probe: `$TMPDIR/za-picker-inventory-probe.py`.

Code inspection: picker errors emit `ready=false`, clear entries, and keep the failed path for retry; the panel gates the binding and scan on readiness. The platform watcher clears mapping and scope, and unmount invalidates pending picker responses. This is not an integrated browser or real NAS proof; the requested Dev preview remains for UAT.
