---
type: quick
slug: phase-52-code-review-befunde-ohne-tests
status: planned
source_review: .planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-REVIEW.md
findings: [CR-01, WR-01, WR-02, WR-03]
files_modified:
  - frontend/src/v2/components/Dialogs/MatchRomDialog.vue
  - docs/FRONTEND_ARCHITECTURE.md
  - backend/alembic/versions/0144_rom_scan_version_transitions.py
  - backend/handler/metadata/sony_serials.py
  - docs/BACKEND_ARCHITECTURE.md
  - .planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-07-SUMMARY.md
  - .planning/quick/261127-j5p-phase-52-typecheck-fehler-ohne-test-nder/SUMMARY.md
must_haves:
  truths:
    - "A proven scan-replacement retry derives its request from the freshly fetched canonical ROM and changes only the manually selected candidate and cover."
    - "Alembic reports one Phase 52 migration head, with the scan-version-transition schema applied after exact catalog exclusions."
    - "Only documented official PS3 serial prefixes are removed from provider-only terms; an unsupported identifier or a serial-only term remains a non-empty query."
    - "The Phase 52 whitespace receipt and the earlier quick-task summary accurately describe the planning-artifact correction."
  artifacts:
    - path: frontend/src/v2/components/Dialogs/MatchRomDialog.vue
      provides: Canonical-ROM-based, bounded manual-match replay
    - path: backend/alembic/versions/0144_rom_scan_version_transitions.py
      provides: Linear dependency after exact catalog exclusions
    - path: backend/handler/metadata/sony_serials.py
      provides: Documented official-prefix PS3 serial allow-list and non-empty provider term guard
  key_links:
    - from: MatchRomDialog.vue
      to: useScanReplacementRecovery
      via: recovered canonical ROM becomes the retry payload base
      pattern: "createClassicMatchPayload\\(recovery\\.rom"
    - from: 0144_rom_scan_version_transitions.py
      to: 0143_exact_catalog_exclusions.py
      via: Alembic down_revision
      pattern: 'down_revision = "0143_exact_catalog_exclusions"'
---

<objective>
Repair all four Phase 52 code-review findings at their causes without adding,
modifying, or running tests or browser automation.

Purpose: preserve fresh scan metadata during a bounded manual-match retry,
restore a safe linear migration history, prevent arbitrary PS3 title tokens
from being stripped, and make the planning evidence truthful.
Output: corrected replay and serial contracts, one migration head, and clean,
accurate Phase 52 receipts.
</objective>

<context>
@CLAUDE.md
@.claude/skills/backend-development/SKILL.md
@.claude/skills/frontend-v2-components/SKILL.md
@.planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-REVIEW.md
@frontend/src/v2/components/Dialogs/MatchRomDialog.vue
@frontend/src/services/api/rom.ts
@frontend/src/v2/composables/useScanReplacementRecovery/index.ts
@backend/handler/metadata/sony_serials.py
@backend/handler/metadata/igdb_handler.py
@backend/handler/metadata/moby_handler.py
@backend/handler/metadata/ss_handler.py
@backend/alembic/versions/0143_exact_catalog_exclusions.py
@backend/alembic/versions/0144_rom_scan_version_transitions.py

<interfaces>
`romApi.updateRom()` serializes all mutable metadata fields from its ROM
argument. `recoverScanReplacement()` returns `status: "recovered"` only for
the server-approved scan transition and supplies the canonical `rom` plus its
`expectedVersion`. `createClassicMatchPayload(base, matchedRom, cover)` is the
existing bounded projection for the user's selected candidate and cover.

`prepare_ps3_serial_title_term()` is called only on the established PS3 paths
for IGDB, MobyGames, and ScreenScraper before their existing normalizers and
provider queries. `0143_exact_catalog_exclusions` currently follows
`0149_folder_download_component_kind`; `0144_rom_scan_version_transitions`
must follow `0143`, not fork from `0149`.
</interfaces>
</context>

<tasks>
<task type="auto">
  <name>Task 1: Replay a manual match from the recovered canonical ROM</name>
  <files>frontend/src/v2/components/Dialogs/MatchRomDialog.vue, docs/FRONTEND_ARCHITECTURE.md</files>
  <action>Resolve CR-01 at the retry boundary. Keep the initial payload based on `targetRom`, but after `recoverScanReplacement(targetRom.id, error)` reports `recovered`, build a new retry payload with `createClassicMatchPayload(recovery.rom, payload.matchedRom, payload.cover)` and submit it with `recovery.expectedVersion`. Retain only the intentional candidate and cover selected by the user; do not carry `name_sort_key`, summary, provider IDs, raw metadata, or any other stale field from `updatedRom` into the retry. Preserve the existing one-retry classification, locale capture, dialog state, store update, and separate provider-media-conflict flow. Update the frontend architecture documentation to state that scan-replacement retries rebuild from the canonical server ROM and replay only the explicit manual selection. Do not add, modify, or run tests or browser automation.</action>
  <verify>
    <automated>cd frontend &amp;&amp; npm run typecheck &amp;&amp; npm run build &amp;&amp; trunk check src/v2/components/Dialogs/MatchRomDialog.vue ../docs/FRONTEND_ARCHITECTURE.md</automated>
  </verify>
  <done>A classified replacement retry cannot overwrite intervening scan metadata, while its selected match and chosen cover remain applied exactly once.</done>
</task>

<task type="auto">
  <name>Task 2: Linearize migrations and narrow PS3 serial preparation</name>
  <files>backend/alembic/versions/0144_rom_scan_version_transitions.py, backend/handler/metadata/sony_serials.py, docs/BACKEND_ARCHITECTURE.md</files>
  <action>Resolve WR-01 by changing only `0144_rom_scan_version_transitions.down_revision` to `0143_exact_catalog_exclusions`, retaining the existing revision IDs and upgrade/downgrade bodies so installations that have already applied the fork still use Alembic's normal revision graph without a destructive rewrite or merge migration. Resolve WR-02 in the shared PS3 helper: replace the generic four-letter matcher with a case-insensitive, documented allow-list of official PS3 disc and PSN prefixes (BCAS, BCES, BCJS, BCKS, BCUS, BLAS, BLES, BLJM, BLJS, BLKS, BLUS, NPEA, NPEB, NPJA, NPJB, NPJU, NPUB, NPUA, NPUH, NPJJ, NPJG, NPHA, NPHB), each followed by the existing compact-or-hyphenated five-digit suffix. Keep boundary checks, bracket/delimiter cleanup, source-name immutability, platform gating, and the three existing provider call sites. If removing the recognized serial would yield an empty or whitespace-only term, return the original normalized input so no provider receives an empty title query. Update backend architecture documentation with the allow-list, provider-only/non-empty-query contract, and the linear migration order. Do not add, modify, or run tests, fixtures, pytest, Vitest, Playwright, or browser automation.</action>
  <verify>
    <automated>cd backend &amp;&amp; uv run alembic heads &amp;&amp; trunk check alembic/versions/0144_rom_scan_version_transitions.py handler/metadata/sony_serials.py ../docs/BACKEND_ARCHITECTURE.md</automated>
  </verify>
  <done>`alembic heads` reports exactly the one expected head, `GAME-12345` remains intact, documented official compact/hyphenated PS3 serials are removed only on PS3 provider paths, and a serial-only term is not reduced to an empty query.</done>
</task>

<task type="auto">
  <name>Task 3: Correct whitespace and the inaccurate prior receipt</name>
  <files>.planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-07-SUMMARY.md, .planning/quick/261127-j5p-phase-52-typecheck-fehler-ohne-test-nder/SUMMARY.md</files>
  <action>Resolve WR-03 by removing the extra blank line at EOF from `52-07-SUMMARY.md` and preserve all factual Phase 52 content. Amend the earlier `261127-j5p` quick summary to state truthfully that the Phase 52 summary required the whitespace correction, rather than claiming no planning-artifact edit was necessary; do not alter its recorded production behavior or verification outcomes beyond the corrected receipt. Do not create test files or execute any test suite or browser automation.</action>
  <verify>
    <automated>git diff --check 5227108ff01cb208b22b1bf1c1ee49e2cf633a38..HEAD &amp;&amp; trunk check .planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-07-SUMMARY.md .planning/quick/261127-j5p-phase-52-typecheck-fehler-ohne-test-nder/SUMMARY.md</automated>
  </verify>
  <done>The review range has no whitespace diagnostics and both receipts accurately record the planning-artifact change.</done>
</task>
</tasks>

<threat_model>
| Threat | Disposition | Mitigation |
| --- | --- | --- |
| Stale client state overwrites completed scan metadata | mitigate | Rebuild the retry payload from the recovered canonical ROM and retain only candidate/cover. |
| Migration branch leaves deployments at ambiguous heads | mitigate | Chain 0144 after 0143 and verify the static Alembic graph has one head. |
| Filename text removes valid title terms or emits an empty provider query | mitigate | Official-prefix allow-list, PS3 platform gate, and original-term fallback after empty removal. |
| Review evidence misstates whitespace status | mitigate | Remove the precise EOF blank line and correct the prior quick receipt. |
</threat_model>

<verification>
Run only static/scoped checks: frontend typecheck and build, scoped Trunk, the
non-mutating `alembic heads` graph inspection, and `git diff --check`. Do not
create, modify, or run any test, fixture, test suite, or browser automation.
</verification>

<success_criteria>
All four review findings are closed at their root cause, the static gates above
pass, and the final diff contains no test-file change.
</success_criteria>
