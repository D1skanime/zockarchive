---
id: 261127-uat-runtime-evidence
job_id: 261127-4490
status: partial-runtime-evidence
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
  - 702a13b2f
---

# Quick task: isolated Phase 52 runtime evidence

## Umsetzung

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
- `frontend` typecheck and production build passed; no test suite was run.
- The scan summary's missing `settings.scan-priority.selected` localization
  key is now present in every maintained locale; typecheck and build passed
  again after that focused correction.

## Bekannte Einschränkungen

- This quick task did not complete the remaining deletion/exclusion/reimport
  cleanup, conflict, scan viewport/theme, or placeholder acceptance matrix.
- The retained temporary proxy loaded the authenticated Firefox game/download
  route but left `/scan` blank at both viewports even after temporary websocket
  Upgrade and `/ws/` forwarding. Its request-aborted/current-user console
  diagnosis is retained as a harness limitation, not as visual evidence.
- A fresh single-application run removed that proxy and the duplicate-start
  variable. Firefox completed generated-account login and a direct `/scan`
  reload, but the desktop screenshot remained blank after the bounded wait.
  This is a retained browser-harness diagnostic, not Scan or placeholder
  acceptance evidence.
- The temporary runner's post-fix Firefox process exceeded its bounded wait
  before producing a new receipt after its Vite process had to be restarted.
  It is therefore not evidence that the translated label was rendered; the
  completed typecheck/build is the only verification of that narrow follow-up.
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
