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
- Firefox successfully logged into the isolated app and opened the game detail
  and 576-member download selection dialog. Screenshots, product SHA, request
  statuses, and ZIP receipt are retained under
  `$TMPDIR/pgdp34-c369bcce726c4f8aa28140bb8775f034-81jlqczb/evidence`.
- `frontend` typecheck and production build passed; no test suite was run.

## Bekannte Einschränkungen

- The final Firefox `download` event is still unproven. Two real retries ended
  before handoff because Playwright encountered an intercepted checkbox label
  and then a delayed game-downloads locator. The server attachment/cache ZIP
  receipt is not represented as a browser-saved ZIP.
- This quick task did not complete the remaining deletion/exclusion/reimport
  cleanup, conflict, scan viewport/theme, or placeholder acceptance matrix.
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
