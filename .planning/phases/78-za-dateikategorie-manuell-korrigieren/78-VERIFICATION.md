---
status: passed
review_fix: 7c962b98d
---

# Phase 78 Verification

## Technical evidence

- `npm run typecheck` passed.
- `npm run build` passed. It retained pre-existing CSS `:deep` and third-party PDF `eval` warnings, but completed successfully.
- Scoped `trunk fmt` and `trunk check` passed for every changed source and documentation file.
- No tests, browser automation, external service requests, deployment, Dev data mutation or production mutation were performed before UAT.
- Root accepted the Live UAT. Afterwards, the directly affected frontend API
  service test and the isolated Phase34 endpoint harness passed; their
  post-UAT coverage distinguishes explicit Unassigned from reset to scanner
  detection. Full regression remains owned by ki-run.

## Requirement coverage

- Files is the sole editor: per-file pencil and selected-checkbox batch action reuse `setFileDownloadCategory` and the established `rom.edit` capability.
- Explicit Unassigned remains a concrete category. The editor's separate
  **Use automatic detection** action sends `category: null` plus
  `reset_to_detected: true`; only that explicit signal clears the manual
  override and exposes the scanner category again. A plain null-category
  request retains the established explicit Unassigned behavior used by manual
  removal.
- Download selection has a distinct Edit action that routes to the matching Files member without invoking a checkbox or queue operation.
- The shared detail refresh supplies the same persisted override projection to Files and a freshly opened selection dialog. Backend source-byte/path/hash behavior is unchanged because no backend mutation path changed.
- Manual PDF shortcut, its existing API use, and manual display route remain in place.

## Accepted Human Live UAT

### Neu/geändert

1. In the existing Dev-only fixture ROM, use a 1 KiB file named
   `fg-optional-bonus-soundtracks.bin`. The established scanner token order
   detects it as Soundtrack. Change it to Main game through its Files-row
   pencil, reload, run the regular existing scan, reload again and confirm the
   main-game category persists.
2. Select several Files-tab rows, change them together to DLC or Expansion, and confirm their mixed current-category context and the category outcome.
3. Set one fixture file explicitly to Unassigned, then use **Use automatic
   detection** on `fg-optional-bonus-soundtracks.bin`. After reload, confirm
   the former stays Unassigned while the latter returns to Soundtrack. This
   proves that reset and Unassigned have distinct durable results.
4. Open Download selection, use Edit beside a member, and verify it opens the exact Files row without selecting a download, creating or resuming a queue item, or changing the group selection.
5. Reopen Download selection after refresh and verify category groups, member counts and total sizes match the Files projection.
6. Check a write-permitted user succeeds and a non-permitted user sees no available edit action. Force an API error if the established Dev procedure permits it and confirm no success message appears.

### Nur umgestellt, muss aussehen wie vorher

1. Files-tab download, copy-link, checkbox selection and PDF manual shortcut, open, remove and reassign behavior on desktop and mobile.
2. Existing download selection checkboxes, group disclosure and queue behavior on desktop and mobile.

No main, release, Portainer restart or deployment approval is implied.

## Root handoff

Root owns `ki-run uat` and the existing Dev browser session. Do not create or
copy production data. If the Dev fixture ROM does not already contain enough
small files for the batch step, add only two further non-production 1 KiB
members, `fg-optional-dlc.bin` and `fg-optional-expansion.bin`, then let the
regular scan create their inventory. Do not start a transfer. These three
small files cover single reassignment, reset-to-detection and batch category
editing without using the production source or a large download.
