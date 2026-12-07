---
id: 261207-ou6
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: bea946a852c9898d9eed322f5282be53410179d0
---

# Add visible provenance to the real PC Cover catalog

## Goal

Make every card in the actual PC Cover subtab state its authoritative source,
without changing candidates, selection, uploaded files, legacy references, or
the owner-specific mutation paths. Root performs the browser check after the
quick gate.

## Locked evidence and constraints

- The accepted Hero presentation, animated import, 10-MiB feedback, provider
  quota behavior, and unchanged Cyberpunk full-refresh snapshot are out of
  scope. Do not touch Hero, provider-import, placement, upload-limit, or media
  mutation behavior.
- The UAT route renders `PcCoverMediaTab.vue`, not the owned-media subtabs.
  It currently renders `rom.pc-media-role-cover` as the card source for both
  `legacyCoverUrl` and each owned candidate, even though the current response
  data already carries owned-media `origin` and `provider` fields.
- Both parents construct the shared target: `MediaTab.vue` for the main-game
  endpoint and `PcDlcMediaTab.vue` for the download-set component endpoint.
  The correction must preserve those separate endpoint, content URL, selection,
  version, deletion, and refresh contracts.
- Provider-backed owned covers must display their actual provider name when
  present, otherwise the existing localized generic provider label. Uploads
  must display the existing localized upload label. A legacy original cover has
  no authoritative origin field, therefore it must use an explicit localized
  `unknown legacy source` label. Never infer source from a filename, URL,
  owner path, or provider ID.
- Do not add, modify, or run tests before Root UAT. Do not run browser
  automation, Docker/container work, external-provider requests, media imports,
  regressions, merges, pushes, or releases.

## Execution plan

1. **Carry authoritative owned-cover provenance through both target adapters.**
   - Files: `frontend/src/v2/components/GameDetails/pcCoverMediaTarget.ts`,
     `frontend/src/v2/components/GameDetails/MediaTab.vue`, and
     `frontend/src/v2/components/GameDetails/PcDlcMediaTab.vue`.
   - Extend the narrow shared `PcCoverCandidate` contract with only the
     source fields already supplied by the respective generated owner models:
     owned-media origin and nullable provider. Keep the role filter and every
     endpoint/version/content callback exactly as today.
   - Map main-game `RomOwnedMediaSchema` and download-set
     `PcComponentOwnedMediaSchema` cover rows into that contract. Main-game
     candidates remain restricted to active rows with an owned path. Component
     candidates retain their current component-owned cover catalog behavior.
   - Represent the main-game original cover as an explicitly unknown legacy
     source in the target contract. Do not add a claimed source for it, do not
     use its URL or path as provenance, and do not introduce a synthetic legacy
     item for download sets that do not provide one.

2. **Render source badges in the shared PC Cover catalog and localize the
   unknown legacy label.**
   - Files: `frontend/src/v2/components/GameDetails/PcCoverMediaTab.vue`,
     `frontend/src/locales/*/rom.json`, and
     `docs/FRONTEND_ARCHITECTURE.md`.
   - Add a small typed presentation helper in the existing cover composite (or
     its already-owned typed target module if that is the clearer boundary) so
     each owned cover resolves to its actual provider string, generic provider
     fallback, or uploaded-to-ZockArchive label. Render that value using the
     existing `za-shot__source` card convention for each candidate instead of
     the generic `Cover` role label.
   - Render the original `legacyCoverUrl` with a distinct translated unknown
     legacy-source label, while keeping its card label, preview, select-original
     action, delete action, and lightbox indexing unchanged. Do not silently
     classify it as provider or upload.
   - Add one semantically named ROM locale key for the unknown legacy source to
     `en_US` and every existing locale, translated and alphabetically sorted.
     Reuse the existing provider and upload source keys rather than duplicating
     their text. Update the frontend architecture media-management description
     to state that PC Cover provenance comes from owner response fields and
     legacy sources remain explicitly unknown.

3. **Perform the permitted static quick gate and prepare Root UAT.**
   - Files: `.planning/quick/261207-ou6-erg-nze-die-sichtbare-herkunft-f-r-cover/SUMMARY.md`
     and `.planning/STATE.md`.
   - Review the final diff, preserve the repository line-size/decomposition
     rule, and run only frontend typecheck, production build, and locale
     parity/sort validation if these do not execute tests. Do not start Vitest,
     pytest, any full regression, browser automation, or a live provider call.
   - Record the exact static checks and a waiting-for-UAT handoff. Root checks
     `http://127.0.0.1:3100/rom/24?tab=media&subtab=cover` after reload: every
     main-game owned cover shows its provider or upload provenance; an original
     legacy cover states unknown legacy origin rather than guessed provenance;
     and a download-set cover target keeps its component provider/upload
     provenance. Root also confirms selection/deletion controls and cover
     inventory are unchanged. Do not claim browser UAT, regression, merge,
     push, or release passed.

## Acceptance

- The real PC Cover tab gives every owned cover a visible provider or upload
  source based only on response data, for both main-game and download-set
  owner targets.
- The legacy original-cover card is visibly and honestly labeled as unknown
  legacy source, with no provenance inferred from storage or URL text.
- Existing cover actions, target endpoints, media contents, active selection,
  quotas, placements, and inventories are untouched.
- The quick task records only permitted static verification and Root's pending
  browser UAT handoff.

## Handoff

Create `SUMMARY.md` only after the implementation, static quick gate, and
commit. It must list the commit, exact checks, and Root's outstanding
provenance verification without claiming UAT or regression acceptance.
