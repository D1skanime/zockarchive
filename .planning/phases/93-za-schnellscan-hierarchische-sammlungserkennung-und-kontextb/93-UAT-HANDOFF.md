# Phase 93: Dev acceptance handoff

The human owns browser and Dev acceptance. Use the authorized GB platform mapping, with the NAS read-only. Do not start a library-wide scan, load run or release.

## New or changed

1. Select only GB on the Scan page. Inventory the mapping root and continue any partial inventory until complete. Verify that counts are provisional while incomplete. Page through the candidate preview, then enter a narrower mapping-relative folder or file path and refresh for a bounded sample.
2. Inspect at least two differently or freely named folders, preferably including a nested folder and direct ROM files. Quick-scan only a small selected scope. Verify distinct paths and individual game recognition, and that a parent folder named DE alone does not establish a region.
3. In an ambiguous folder, inspect reason and impact, confirm a structure choice, inventory again and repeat. Verify reuse for unchanged content, then revoke and verify reconsideration. Use “Später” on another ambiguous branch and confirm that safe sibling games remain available while the deferred branch is excluded. Change only isolated Dev fixture data if needed, never NAS names or contents.
4. With a separate platform, inventory a real multidisc game and verify it remains one group. Where a safe existing consolidated test entry is available, verify it is protected and reported as a conflict, without automatic replacement.
5. Check stale and partial states, permissions, and desktop and phone presentation. Inspect the Scan and folder-review stories as well.

## Only rearranged, should look as before

No unrelated existing page or shared primitive was redesigned. The scan form retains its existing platform, provider and scan options.

## Limits and follow-ups

Candidate preview retains up to 100 previous-page cursors, while forward paging remains available. Folder choices are local and do not confirm identity or region. Qualified cartridge extensions include GB/GBC/GBA and additional supported cartridge platforms; ambiguous formats remain conservative. Existing inventories may revisit the full selected scope; no large-scale latency, concurrency or provider claim is made. The later reversible correction follow-up must include preview, preservation and restart recovery, followed by contextual learning. A separately authorized large-scale comparison should measure bounded NAS listings, memory, DB queries, provider and hash work and UI latency against a frozen baseline, without using these small samples as scale evidence.

## Wave 6 retry after failed Dev UAT

Dev stand `286c1f9fbaa743ad126fe5c291485d0a1cfee1d3` did not pass. On mapping 2 revision 1 the operator successfully previewed exactly one candidate for each of these file scopes:

- `DE - Version/Darkwing Duck (Germany)-d1sk/Darkwing Duck (Germany).gb`
- `Japan - Version/3-pun Yosou - Umaban Club (Japan)-d1sk/3-pun Yosou - Umaban Club (Japan).gb`

Both corresponding scan-operation POSTs returned 409. The retained access logs do not contain response details, so their precise historical cause is unknown. The unchanged, realistic isolated SQLite/HTTP reproduction admitted both requests with 202; it does not prove the Dev failure is fixed. Repeat precisely these file-scope preview and selected quick-scan actions, not the general scan button, with providers disabled or frozen. If a conflict recurs, record the displayed distinct conflict message and safe server `detail`, without credentials or headers.

The 2544 listing count can stay constant while validation progresses. The UI now separately displays validated directories. The original run no longer exists, so its actual progress versus a stall could not be established. Repeat only the bounded progress observation and report whether validation advances.

A real bounded multidisc scope already exists: Sega Saturn mapping 12, revision 1, relative path `Panzer.Dragoon.Saga.EUR.SATURN-d1sk`. It contains four CUE/BIN disc pairs with associated BWT files. Inventory only that folder, inspect the `possible_multidisc` reason and explicitly confirm one game, then verify one candidate retaining the four discs. Do not rename, copy or write NAS contents. The separate loose Dreamcast discs may remain uncertain; do not force them together.

## Wave 6 Dev recheck on 5829e4ebc

The operator confirmed that both previously documented GB file previews still showed exactly one candidate, but both scan admission requests returned HTTP 409. A read-only Dev diagnosis established `missing_storage_content`: the validated regular file was incorrectly passed to directory-only `RESOLVE`. Quick `261230-ud7` now uses safe `STAT` for exactly admitted regular files; directory resolution and snapshot bindings remain in force. The isolated HTTP/capability probe passed for both path shapes without starting a worker. The real Dev scan remains unverified.

The Saturn preview for the selected `Panzer.Dragoon.Saga.EUR.SATURN-d1sk` scope passed: 12 files, one game after explicit confirmation, decision reused after inventory refresh and the question returned after revocation. The test decision was revoked; no Saturn scan was performed. Preserve this successful evidence without rerunning it. Classifier version 5 invalidates earlier evidence for future reuse; saved decisions remain stored and may need renewed confirmation on a fresh inventory.

For the next Dev recheck, repeat only the two open GB file-scope previews and their respective **selected quick scan** actions. Confirm actual scan start and individual recognition. Do not use the general scan button or run a full library scan. The source NAS remains read-only. Do not repeat the passed Saturn preview workflow.

## Wave 6 Dev recheck on e412396a6

The human verified the unchanged Darkwing Duck file-scope preview contained one candidate and scan admission returned HTTP 202. Its worker then failed after a MariaDB lock wait on the scan execution slot; no games were processed. The second GB scan was not started. The active slot was subsequently free. Existing Saturn preview, reuse and revocation evidence remains valid.

Quick `261230-v4m` corrected nested mapping reads to reuse the owning fenced session. In isolated MariaDB 11.3.2 the real operation worker, repository claim, inventory snapshot, candidate lookup and publication guard completed for one candidate; a completed attempt was then rejected by the fence. Filesystem and downstream scan/provider work were fixture doubles. No real NAS scan or metadata recognition was proven by that probe.

Repeat only the two open GB file-scope flows, Darkwing Duck and 3-pun Yosou: refresh their inventories, start each through selected quick scan, and check worker completion and individual recognition. NAS remains read-only; do not start a library full scan. Do not repeat the already passed Saturn preview.

## Wave 6 Dev recheck on 3ecb4e633

The human confirmed Darkwing Duck file preview and HTTP 202 admission; the worker reached `snapshot_entries` without the prior MariaDB lock timeout. It then blocked with zero games. Read-only Dev analysis identified historical catalog ownership: collection ROM 1 and game ROM 8 overlap Darkwing Duck, and collection ROM 3 overlaps 3-pun Yosou through mapping-relative historical RomFile paths. These are protected legacy conflicts, not candidates to delete, move, split or override. Saturn preview, decision reuse and revocation remain passed; do not repeat them. Loose Dreamcast archives remain uncertain.

Quick `261230-vgz` makes relevant historical overlaps candidate-specific and publishes a bounded affected candidate path and reason through the authorized scan results. Isolated MariaDB worker evidence shows a blocked result and denial to another actor. On commit `e840e8cf4`, a new read-only Dev process using the matching module identified both reported GB paths as conflicts and the following separate path as `new` without an owner. No Dev scan was started in this check.

For the next bounded Dev check:

1. Retry only the selected Darkwing Duck file scope to verify that the existing protected overlap is reported with its path and a clear legacy-conflict reason, with no automatic correction. The second GB file has the same confirmed conflict category and need not be rescanned.
2. For the remaining successful end-to-end scan proof, use Game Boy Advance mapping 3, revision 1, file scope `De - Version/007 - Everything or Nothing (Germany)-d1sk/007 - Everything or Nothing (Germany).gba`. It was read-only verified present and `new` without an owner; inventory this exact file, confirm one candidate, and start only its selected quick scan. Verify worker completion and individual recognition with provider calls controlled as required by the UAT environment.

NAS stays read-only. No full scan, automatic legacy correction, release or already passed Saturn recheck is authorized.

## Wave 6 Dev recheck on f701cffd6

The human verified that Darkwing Duck was blocked with the exact path and a clear legacy-conflict message; only that test operation was stopped. The selected conflict-free GBA file scan `d26261f8-446c-425c-a262-55612d7d9b04` created ROM 10, recorded one completed item and had totals 1/1/0, but the operation remained interrupted after reload even though RQ reported Job OK. Individual recognition obtained ScreenScraper, LaunchBox and Libretro matches. Saturn preview, grouping, reuse and revocation remain passed. Do not repeat these passed cases.

Quick `261230-vv3` corrected the conflict check for a `RomFile.file_path` of `.` only when the owning ROM is uniquely mapped and the filename matches. An inventory rejection is reported as blocked rather than worker loss, while stale attempts remain fenced. An isolated MariaDB probe with the actual worker and scanner reached durable completed twice with one ROM and the same ID on repeat. It used a temporary fixture, disabled or substituted external services and a lightweight schema, not the production database.

For the next Dev recheck, repeat only the existing ROM 10's exact GBA file scope `De - Version/007 - Everything or Nothing (Germany)-d1sk/007 - Everything or Nothing (Germany).gba` through the selected quick-scan flow. Verify the operation remains completed after reload, totals remain consistent and the existing ROM is reused without a duplicate. No full scan or NAS writes.

## Wave 6 Dev result on 971114fd7 and folder-picker follow-up

The human confirmed that the selected GBA 007 scan remained completed after reload, reused ROM ID 10 and created no duplicate. The legacy-conflict display and Saturn multidisc preview, reuse and revocation remain passed. Preserve these results; do not repeat them.

Quick `261230-wmp` adds a read-only platform folder picker using the existing mapping-bound storage browse endpoint. An isolated composable probe passed the selected `DE - Version` scope to inventory; a separate SQLite inventory probe returned a DE candidate and no Japan sibling. The storage adapter in that backend probe was a fixture, and browser/real NAS behavior remains unverified. Browse failure blocks inventory rather than silently selecting the root; platform changes discard the former scope and preview.

For the next live UAT, select exactly Game Boy, click the existing `DE - Version` folder, generate preview and confirm every displayed candidate is below `DE - Version/` with no sibling folders. This is preview only: do not start a scan or a library-wide scan. NAS remains read-only. No regression, merge or release has been approved.

## Wave 6: review corrections and Switch folder recovery

The orchestrator deploys the exact reported commit with the central ki-run UAT path. Earlier passed Wave 6 checks remain valid; do not repeat them or start a library-wide scan. NAS remains read-only.

**Neu/geändert**

1. On Switch mapping 9 revision 1 select only `Fear Effect 2`, refresh the inventory and scan the one selected candidate. Verify durable completion, reuse of ROM ID 11 without another ROM, and two file entries for the main NSP and update NSP, classified separately. Use frozen or disabled external provider access; do not repeat a provider request on failure. The read-only precheck found two release subfolders with one NSP and one NFO each.
2. In the folder review, confirm and revoke a file-only single-game choice, then refresh and check that the decision is reconsidered.
3. Trigger a stale inventory indication on one platform, then select another platform and verify the previous stale warning and disabled scan state do not carry over. Check the existing same-name nested-candidate scenario without scanning outside an explicitly selected small scope.

**Nur umgestellt, muss aussehen wie vorher**

- The scan folder picker and existing review controls retain their prior presentation on desktop and mobile.

The isolated filesystem and SQLite probes do not establish a real worker/MariaDB first-creation run. The current Dev ROM 11 is an existing recovery case; first-creation behavior remains a separately stated evidence limit. No full scan, merge, release or general regression is authorized by this checkpoint.

## Wave 6: retry after startup import repair

The human reported that Dev `264c5f891510b66d88c4dda49ad571c5ebd64b43` returned HTTP 502 because startup could not import `_open_root`. No scan was started. The compatibility export has been restored, and a full `main`/`startup` import succeeded inside the existing ZA container without running its startup lifecycle. The orchestrator deploys the new exact commit and the human repeats only the still-open review and Fear Effect 2 checks above. Earlier passed checks remain valid.

## Accepted Dev Switch recovery on 43774d461

The operator explicitly accepted the targeted Fear Effect 2 Dev UAT at `43774d46103b3b5befa6aebf2ec0808c605861b2`. The backend heartbeat returned HTTP 200. Switch mapping 9, revision 1, retained the existing one-game choice and showed one preview candidate. Scan `1a4dda5c-6f83-4682-94ef-57d388072805` completed and remained completed after reload. The operator reported one matching ROM, existing ID 11, containing both the main game and update 1.0.7 files with no duplicate. No full scan was run. Previously accepted Saturn, legacy-conflict, GBA and GB folder-picker observations remain valid.

This is a recovery scan of an existing ROM; it does not independently prove first creation on MariaDB or large-scale behavior. The feedback does not separately report results for the file-only revocation and stale-platform-warning review cases, so no new browser pass is claimed for those cases. The operator directed handoff to the centrally controlled final regression; no release was authorized.

## Review 02: reused decisions and promotion contract

The previously accepted Fear Effect 2 and earlier Wave 6 evidence remains valid; do not repeat those scans. Quick `261231-cin` hides a reused decision while its new inventory work is still pending or its directory subtree has not been validated. Once the current inventory permits revocation it appears again, with the existing fingerprint and authority checks intact. The isolated SQLite handler probe substituted mapping, locks and filesystem revalidation; it did not prove the actual traversal or browser behavior.

The Phase 93 context and operator explicitly deferred reversible legacy correction. The old promotion removes its parent irreversibly, so it remains blocked, including previously accepted commands. DELETE authorization continues to be checked before replay, and an authorized new request receives HTTP 409 `collection_correction_unavailable`. The older authorization regression expects a first 202; it is unchanged and conflicts with this deferred contract. Reconcile it after UAT in the authorized regression workflow, without weakening security assertions.

**Neu/geändert — desktop and mobile:** The orchestrator deploys the exact committed stand. Using an approved bounded fixture or a read-only existing scope, reuse an already confirmed folder decision, start a fresh inventory and observe while listing is incomplete: the pending decision must not offer an unusable revoke action or remove the current preview. Continue until the relevant structure is validated, revoke it, refresh and verify the question returns. Confirm a stale fingerprint is not accepted. Verify the promotion endpoint returns the specific 409 for an authorized request and still denies requests lacking DELETE permission; do not execute a correction or start a scan.

**Nur umgestellt, muss aussehen wie vorher:** Existing folder review and preview controls on desktop and mobile; pending entries simply do not display an action that cannot yet be performed. NAS is read-only. No full scan, release, merge, push or general regression is authorized at this checkpoint.

## Review 02: accepted desktop revoke and mobile layout follow-up

On Dev `20d7217f953d16061a9c71b64135642f53102399`, the operator confirmed that the Saturn test folder's reused decision had no premature revoke during listing; after completion it was revocable beside one candidate, and revocation restored the multidisc question. The temporary decision was revoked and no scan started. All earlier accepted cases remain valid.

At 390px the operator observed the scan card and review actions extend beyond the viewport. Quick `261231-cx0` addresses intrinsic minimum sizing of the scan grid and non-wrapping picker labels, and wraps long paths in the folder panel and review. Static inspection identifies these as possible contributors; it does not prove which alone caused the live overflow. Typecheck, frontend build and focused Trunk checks passed. An isolated actual HTTP route probe with fake authentication, permissions, mapping and replay established 403 without DELETE and 409 `collection_correction_unavailable` with DELETE, without accepting an operation. The probe did not access the real database.

**Neu/geändert:** On the orchestrator-deployed exact commit, at 390px verify the scan card, long folder names, review choices including `Ein Spiel`, and `Fortsetzen` remain visible and usable without horizontal scrolling. Exercise the limited review controls without starting a scan. Repeat the layout and controls on desktop. No prior scan, accepted revoke scenario, promotion action, full scan or provider request needs repeating; NAS remains read-only.

**Nur umgestellt, muss aussehen wie vorher:** Desktop scan configuration and folder review retain their normal arrangement. Responsive stories are `Scan/Zusammengesetzt/FolderStructureReview/MobileLongPath`, `Scan/Zusammengesetzt/ScanFolderPanel/Mobile` and `Scan/Zusammengesetzt/ScanFolderPicker/Mobile`; they are not browser-verified by the agent. No merge, push, release or complete regression is authorized at this checkpoint.

## Saturn inventory restart after revocation

The operator confirmed on Dev `6bb32f9f3` that folder actions are visible at 390px and desktop. A select value mirror extends document scroll width to 563px; the operator excluded a broader UI redesign. Previous accepted evidence remains valid.

The new Saturn inventory request returned 409. Read-only Dev inspection confirmed mapping 12 revision 1 and the requested scope as an existing directory. Four pending unexpired runs for the same actor, mapping and scope had decision watermarks 0, 2, 2 and 5, while the latest decision event was 5. The existing limit counted all four, including three already invalidated capabilities, and rejected fresh admission. The isolated SQLite probe showed the corrected actual admission accepts a fresh current-watermark run, still rejects a fifth valid run, and the actual review handler still rejects a stale run. The probe substituted mapping health for that review call; it does not replace live UAT.

**Neu/geändert:** After central deployment of the exact commit, select only Saturn mapping 12, revision 1 and `Panzer.Dragoon.Saga.EUR.SATURN-d1sk`. Start a fresh inventory and advance the bounded review to the existing open multidisc question. Verify no recurrent 409 and that the previously revoked decision is not silently reinstated. Do not start a scan or change NAS files. Repeat neither earlier accepted scopes nor a full scan.

**Nur umgestellt, muss aussehen wie vorher:** No UI changes in this quick correction. No general regression, merge, push or release is authorized by this checkpoint.

## Accepted Saturn inventory restart on baef4eb49

The operator reported that the bounded Dev recheck passed against the actual inventory endpoint on `baef4eb49d604d32151b5e46be05983c686fdf82`. After the previous revocation, mapping 12 revision 1 and the selected Saturn scope returned HTTP 200 at generation 1; continuation returned HTTP 200 at generation 2 with 12 entries, `possible_multidisc` and `decision=null`. No repeated 409, scan or NAS write occurred. This was an endpoint recheck, not an additional browser examination. Previously accepted results, including the 390px and desktop folder-action visibility check, remain valid. The separate select mirror overflow remains known and outside this correction.

Wave 6 evidence is accepted. This is not `ki-run accept`, central regression, merge, push or release approval. The old collection-promotion authorization test still expects 202 where the approved deferred contract returns 409; it was not altered or rerun. Central regression and any subsequent decisions belong to the orchestrator. Reversible legacy correction and contextual learning remain follow-up work.
