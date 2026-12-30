# Wave 6 checks

Tested stand `2c0f9cc19`, including page integration `80d485041` and subsequent review fixes. The Storybook count was repeated at this stand.

- `NODE_OPTIONS=--max-old-space-size=6144 npm run typecheck` and `npm run build` passed after the review fixes. Build emitted CSS and dependency warnings. Earlier targeted Trunk, locale checks and Python compilation passed as recorded in 93-07-SUMMARY.md.
- `ki-storybook-check za --base main --job 261230-4d35 --wave 6` passed; evidence `.planning/ki-run/261230-4d35.storybook-waves.json`.
- Review fixes have isolated probes for single-file identity, PC/PS3 decisions, selected-file preview, deferred sibling branches, grouped CUE and request replay. The reviewer rechecked the last reported decision loop and found no further concrete blocker in inspected paths. HTTP/browser, real mapping, real providers, database concurrency and human Dev acceptance remain untested.
- No new tests, test suites, browser, NAS, provider, load run or release were performed. See 93-UAT-HANDOFF.md for the bounded human Dev steps.

## Bausteine und Storybook

- `frontend/src/v2/components/Scan/ScanFolderPanel.vue`: new composed inventory and preview panel; story `Scan/Zusammengesetzt/ScanFolderPanel` shows inventory states and paging.
- `frontend/src/v2/components/Scan/ScanViewContent.vue`: changed scan composition; its story covers normal, empty, many/long and error states, with Quick 261230-rc8 correcting many/long data.
- `frontend/src/v2/views/Scan.vue`: actual full page story under `Im Einsatz/` for desktop, tablet and phone. Human should inspect these stories in Dev.
- `frontend/src/v2/components/Scan/FolderStructureReview.vue`: updated deferral states and story. Reusable for mapping-bound review; human should inspect the confirmed and deferred states.

## Failed Dev UAT and bounded retry preparation

The human reported the `286c1f9fbaa743ad126fe5c291485d0a1cfee1d3` Dev UAT failed. Details and the two already successful file previews are in 93-UAT-HANDOFF.md. Quick corrections: `261230-uda-inventory-progress` adds validation progress; `261230-ud7-einzeldatei-scan-409` distinguishes conflict messages, but the original 409 cause remains unproven; `261230-4d35-multidisc-uat` enables explicit grouping and documents the already mapped Saturn scope. Their summaries describe probe limits.

At `18b49e7ab`, frontend typecheck and production build passed with 6144 MiB Node heap; backend handler/model/endpoint compilation and `git diff --check` passed. The build emitted CSS/dependency warnings. No new tests, full suite, browser, provider request, full scan or release was performed. A new human Dev UAT is required; this is not acceptance.
