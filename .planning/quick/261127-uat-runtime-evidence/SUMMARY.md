---
id: 261127-uat-runtime-evidence
job_id: 261127-4490
status: complete
commits:
  - 1a0102c9c
  - c80319851
  - 1b6175100
  - 3eff36499
  - 276fb8932
  - 056fe2158
  - b393a0f89
  - 7b8674606
  - 23412d14d
  - 3909d944b
  - d33dbd2a3
  - 5f59878db
  - 702a13b2f
  - a0eb82875
  - 1206f698f
---

# Quick task: isolated Phase 52 runtime evidence

## Umsetzung

- Firefox standard delivery was repeated against a disposable, synthetic PS3
  tree larger than 4 GiB. The real UI produced one 4,295,221,176-byte ZIP64
  attachment. After extraction, all 576 source entries (including the game
  root, PS3_DISC.SFB, PARAM.SFO, EBOOT.BIN, nested duplicate basenames,
  Unicode, zero-byte and large sparse members) had zero missing/extra paths,
  size mismatches, or SHA-256 mismatches. The source was 4,295,087,516 logical
  bytes and 2,449,408 physical bytes; the successful extracted copy consumed
  4,297,420,800 physical bytes. The retained evidence records product SHA
  `a0eb82875a8745166af5c8a1a7b6ba99aba74853`.
- Standard-download errors in `PcComponents` now distinguish preparation,
  transfer-session startup, and browser handoff in every maintained locale;
  the existing enhanced-download cancellation text remains intact.
- The established Phase 34 disposable harness now prepares a token-scoped PS3
  fixture, reuses its browser image, and can reserve an explicitly supplied,
  job-owned IPAM subnet when Docker's default address pools are exhausted.
- In the retained isolated run, a 575-member sparse PS3 fixture (4,294,985,632
  logical bytes; 2,347,008 physical bytes) scanned through the real app. An
  eight-member selected manifest produced one extracted, integrity-checked ZIP
  with no missing, extra, or content-mismatched paths.
- Firefox successfully logged into the isolated app, selected four PS3 members
  in the 576-member download dialog, received the final browser download event,
  and saved one ZIP. Its entries have no missing/extra path or SHA mismatch.
  Screenshots, product SHA, request statuses, and ZIP receipt are retained under
  `$TMPDIR/pgdp34-c369bcce726c4f8aa28140bb8775f034-81jlqczb/evidence`.
- Catalog removal with future-scan exclusion returned HTTP 200 and the completed
  scan did not recreate the removed ROM. A separate no-exclusion removal also
  returned HTTP 200 and the completed scan created a new ROM incarnation (3 → 4).
- A deliberately stale update against that current incarnation returned HTTP 409
  from the live isolated backend, confirming the corrected opened-session path.
- A subsequent live isolated scan operation was held only long enough to record
  its own tracked ROM-version advance. Its completed transition matched the
  current incarnation, and the retained stale manual-confirmation request
  returned HTTP 409 with `scan_replaced_version` plus a canonical version.
- `frontend` typecheck and production build passed; no test suite was run.
- The scan summary's count label is available in every maintained locale and
  the corrected lookup renders `0 selected` in the retained Chromium desktop
  and mobile receipts. Typecheck and build passed after the locale addition.
- Firefox now proves the branded no-cover state in the persisted dark theme at
  both required widths. The retained desktop detail view visibly shows the
  ZA-blue deterministic fallback. The final mobile run waits for the actual
  game-detail route, heading, `r-v2-dark`, and a visible SVG data-URI fallback
  instead of using a fixed sleep. A separate mobile control loads a real JPEG
  resource through the same detail view; it is not a fallback data URI and
  reports natural dimensions of 1920 by 1920.
- A delayed-cleanup fencing run removed the active PS3 catalog entry, left its
  exact cleanup intent pending, completed a real isolated PS3 reimport, then
  ran the registered cleanup task. The old intent completed only after
  retaining the newly published media path because it was live-referenced by
  both the fresh ROM and a shared collection control. The fresh file, fresh
  owned-media reference, and shared reference all remained present.

## Bekannte Einschränkungen

- Provider payload and the broader Scan selector matrix remain separate from
  this quick task's completed dark-placeholder and delayed-cleanup evidence.
- The retained temporary proxy loaded the authenticated Firefox game/download
  route but left `/scan` blank at both viewports even after temporary websocket
  Upgrade and `/ws/` forwarding. Its request-aborted/current-user console
  diagnosis is retained as a harness limitation, not as visual evidence.
- A fresh single-application run removed that proxy and the duplicate-start
  variable. Firefox completed generated-account login and a direct `/scan`
  reload, but the desktop screenshot remained blank after the bounded wait.
  This is a retained browser-harness diagnostic, not Scan or placeholder
  acceptance evidence.
- Firefox remained unsuitable for the post-fix Scan receipt because its
  bounded process did not produce a snapshot. Chromium on the same isolated
  runner did render the corrected light-theme Scan UI at desktop and mobile
  widths. The dark-theme shell was captured after using the visible theme
  picker, but its subsequent Scan route showed the mapping-required state, so
  it is not claimed as dark Scan UX evidence.
- The synthetic EBOOT proves archive structure only, never an RPCS3 boot.

## UAT-Hinweise

### Neu/geändert

- In Firefox, choose several nested PS3 files in standard mode and confirm one
  downloaded ZIP preserves the selected relative paths.
- Trigger preparation, session, and browser-handoff failures where the
  controlled environment permits it; confirm each message describes that phase
  and does not blame local folder permissions.

### Nur umgestellt, muss aussehen wie vorher

- Confirm enhanced download cancellation remains its existing folder-picker
  outcome and ordinary ISO/PKG download behavior remains unchanged.

## Evidence

- Full Firefox receipt: `$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-firefox-full-zip-integrity.json`.
- Live scan-conflict receipt: `$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-scan-replaced-version.json`.
- Dark fallback desktop: `$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-dark-placeholder-desktop.png`.
- Dark fallback mobile receipt and screenshot: `$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-dark-placeholder-mobile-final.json` and `phase52-dark-placeholder-mobile-final.png`.
- Real-cover mobile control receipt and screenshot: `$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-real-cover-control-browser.json` and `phase52-real-cover-control-mobile.png`.
- Delayed cleanup-fencing receipt: `$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-delayed-cleanup-fencing.json`.

- Product SHA for the isolated runtime: `23412d14d4ba2874a954e9586731e434d157d2ff`.
- `phase52-standard-zip-receipt.json` records HTTP 201 manifest, HTTP 200
  attachment, eight ZIP entries, and an exact selected-path/content comparison.
- `52-VERIFICATION.md` was updated with only the runtime facts above.
- Fresh diagnostic: `$TMPDIR/pgdp34-e962c35367fa4c54b3d7a0aa3b3d3197-nep0x50s/evidence/phase52-fresh-final-scan-desktop.png`.
  The matching isolated Compose project and path are retained in
  `$TMPDIR/ki-uat-keep.txt`. Its safe facts are Firefox `POST /api/login` 200,
  subsequent `GET /api/users/me` 200, visible setup-folder discovery, and a
  CSRF-protected complete assignment HTTP 200. Its blank Scan screenshot does
  not prove the Scan or placeholder matrix.
- Corrected Scan receipts from the same retained root are
  `evidence/phase52-chromium-scan-desktop-d33.png` and
  `evidence/phase52-chromium-scan-mobile-d33.png`. Their matching sanitized
  JSON receipts record `has_selected: true` and
  `has_unresolved_key: false`. `evidence/phase52-chromium-scan-dark-d33.png`
  proves only the visible dark theme transition, not a completed dark Scan
  configuration screen.
