# Wave 5 checks

Tested implementation `e04cac9f6`, summary `d8e5eef1e`.

- Frontend typecheck, locale parity/sorting and scoped Trunk passed. Typecheck preceded the last story metadata-only change. No browser or Storybook was opened; no new tests or suites were run. See 93-06-SUMMARY.md.
- The component is not yet attached to the scan page; Plan 07 must bind API calls, preserve the request key for `pending`, handle 409 and pass the selected snapshot to scan. No human UAT has occurred.
- German and English copy is provided; other locales currently use English text. The API provides affected case IDs, so unloaded case paths display IDs.
- `ki-storybook-check za --base main --job 261230-4d35 --wave 5` passed; evidence `.planning/ki-run/261230-4d35.storybook-waves.json`.

## Bausteine und Storybook

- `frontend/src/v2/components/Scan/FolderStructureReview.vue`: new composed review component, story `Scan/Zusammengesetzt/FolderStructureReview` with normal, empty, long/many, error and pending states. Reusable for mapping-bound structure review. Human should inspect these stories during acceptance.
