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

## Dev recheck on 5829e4ebc

Human evidence: Saturn selected-folder preview (12 files), explicit one-game decision, reuse after refresh and question after revocation passed; the decision was revoked and no Saturn scan occurred. Both GB file scopes still returned 409. Read-only Dev diagnosis established `missing_storage_content` at directory-only RESOLVE on an admitted file. Quick `261230-ud7` was resumed and corrected in `9b596c97a`; an isolated HTTP/SQLite probe with real storage capabilities accepted both file path shapes, but did not run a worker or prove the real NAS scan. A separate Quick corrects classifier-version invalidation and progress observability (`1349b65e4`).

On `9b596c97a`, frontend typecheck and production build passed with 6144 MiB Node heap; backend handler/model/endpoint compilation and diff check passed. Build emitted CSS/dependency warnings. No new tests, suites, browser, NAS writes, external provider calls or release were performed. Repeat only the two open GB file-scope tests in Dev.

## Dev recheck on e412396a6

The human confirmed one Darkwing Duck preview candidate and HTTP 202 admission. Its worker failed with a MariaDB lock wait before processing games; the second GB scan was not started. The Saturn preview, reuse and revocation remain passed. Quick `261230-v4m` (`da26dfac3`) corrected nested session reuse. An isolated MariaDB 11.3.2 probe used the real operation worker, claim, fence, snapshot, candidate lookup and publication guard; one candidate completed and the completed attempt was rejected by the fence. Filesystem and downstream scan/provider work were doubles, so real NAS and recognition remain unverified. Scoped Trunk, Python compilation and diff checks passed; no new tests, suites, browser or provider calls were made. Repeat only the two open GB scans.

## Dev recheck on 3ecb4e633

Human evidence: Darkwing Duck file admission returned 202 and the worker reached snapshot processing without lock timeout, then blocked before processing games. Read-only analysis found existing historical catalog owners for both GB scopes; the second scan was not started. The Saturn preview, reuse and revocation remain passed.

Quick `261230-vgz` (`e840e8cf4`) preserves overlapping historical entries, narrows conflict comparison to relevant candidates and exposes a bounded path and legacy-conflict reason via authorized scan results. An isolated MariaDB worker probe returned a blocked historical conflict and denied a second actor; an isolated independent candidate was admitted. Typecheck, build, Python compilation, locale parity and scoped Trunk passed. A new read-only Dev process using the matching module reported both GB paths as conflict and the exact GBA scope in 93-UAT-HANDOFF.md as new; the existing running worker was not thereby tested. No NAS writes, live providers or full scans were used. Human Dev UAT remains open.

## Dev recheck on f701cffd6

The human confirmed the Darkwing Duck historical-conflict message. The conflict-free GBA scan created ROM 10 and one completed item with provider matches; RQ reported Job OK, but the operation remained interrupted. No UAT pass was given. Quick `261230-vv3` (`ffe1de129`) fixed the mapped `.` RomFile path handling and classification of source rejection. An isolated MariaDB probe ran actual mapping, scanner, candidate, item persistence and finalization: first scan and repeat both completed, with one ROM and the same ID. The probe used a temporary fixture, external services disabled or substituted, and a lightweight schema; real Dev recheck remains open. Scoped Trunk, Python compilation and diff check passed. No new durable tests, suite, browser or NAS writes were used.

## Dev result on 971114fd7 and folder-picker follow-up

The human confirmed selected GBA 007 operation `e1238dea-6791-4a57-9bd1-ddf8ebf3e1d1` remained completed after reload, reused ROM ID 10 and created no duplicate. Legacy-conflict reporting and Saturn preview, reuse and revocation remain passed. The operator separately requested direct platform subfolder selection and a new preview-only UAT.

Quick `261230-wmp` (`e195ba77f`, evidence `a5bfc333a`) reuses the existing paginated storage browse API and adds the visible picker and story. Typecheck, build, locale checks and Trunk passed. An isolated frontend composable probe passed `DE - Version` to the inventory API; a separate SQLite fixture inventory contained only the DE candidate and no Japan sibling. The backend storage adapter was a double; actual browser and NAS behavior are not proven. No new tests, suites, browser or NAS writes were used. Human preview-only Dev UAT remains open.

## Accepted Dev folder-picker UAT on 9cd0f47ab

The operator explicitly accepted the folder picker: Game Boy was selected, `DE - Version` was clicked without typing, and all 52 displayed preview paths were below `DE - Version/` with no siblings. No scan was started. Earlier accepted Dev evidence remains valid: Saturn multidisc preview, decision reuse and revocation; Darkwing Duck protected legacy-conflict display; and GBA 007 completed after reload using existing ROM ID 10 without duplication. This is a Wave UAT pass, not the central regression, merge or release approval.

## Accepted Dev Switch recovery on 43774d461

The operator explicitly accepted the targeted Fear Effect 2 Dev UAT at `43774d46103b3b5befa6aebf2ec0808c605861b2`. The backend heartbeat returned HTTP 200. Switch mapping 9, revision 1, retained the existing one-game choice and showed one preview candidate. Scan `1a4dda5c-6f83-4682-94ef-57d388072805` completed and remained completed after reload. The operator reported one matching ROM, existing ID 11, containing both the main game and update 1.0.7 files with no duplicate. No full scan was run. Previously accepted Saturn, legacy-conflict, GBA and GB folder-picker observations remain valid.

This is a recovery scan of an existing ROM; it does not independently prove first creation on MariaDB or large-scale behavior. The feedback does not separately report results for the file-only revocation and stale-platform-warning review cases, so no new browser pass is claimed for those cases. The operator directed handoff to the centrally controlled final regression; no release was authorized.

## Accepted Saturn inventory restart on baef4eb49

The operator reported that the bounded Dev recheck passed against the actual inventory endpoint on `baef4eb49d604d32151b5e46be05983c686fdf82`. After the previous revocation, mapping 12 revision 1 and the selected Saturn scope returned HTTP 200 at generation 1; continuation returned HTTP 200 at generation 2 with 12 entries, `possible_multidisc` and `decision=null`. No repeated 409, scan or NAS write occurred. This was an endpoint recheck, not an additional browser examination. Previously accepted results, including the 390px and desktop folder-action visibility check, remain valid. The separate select mirror overflow remains known and outside this correction.

Wave 6 evidence is accepted. This is not `ki-run accept`, central regression, merge, push or release approval. The old collection-promotion authorization test still expects 202 where the approved deferred contract returns 409; it was not altered or rerun. Central regression and any subsequent decisions belong to the orchestrator. Reversible legacy correction and contextual learning remain follow-up work.
