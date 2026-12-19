---
status: human_needed
---

# Phase 78 Verification

## Technical evidence

- `npm run typecheck` passed.
- `npm run build` passed. It retained pre-existing CSS `:deep` and third-party PDF `eval` warnings, but completed successfully.
- Scoped `trunk fmt` and `trunk check` passed for every changed source and documentation file.
- No tests, browser automation, external service requests, deployment, Dev data mutation or production mutation were performed before UAT.

## Requirement coverage

- Files is the sole editor: per-file pencil and selected-checkbox batch action reuse `setFileDownloadCategory` and the established `rom.edit` capability.
- Explicit Unassigned remains a concrete category. The editor's separate Clear action sends `null`, retaining the existing reset-to-scanner contract.
- Download selection has a distinct Edit action that routes to the matching Files member without invoking a checkbox or queue operation.
- The shared detail refresh supplies the same persisted override projection to Files and a freshly opened selection dialog. Backend source-byte/path/hash behavior is unchanged because no backend mutation path changed.
- Manual PDF shortcut, its existing API use, and manual display route remain in place.

## Human Live UAT required

### Neu/geändert

1. On safe Dev BIN fixtures, change a soundtrack file to Main game through its Files-row pencil. Reload, run the regular existing scan, reload again and confirm the main-game category persists.
2. Select several Files-tab rows, change them together to DLC or Expansion, and confirm their mixed current-category context and the category outcome.
3. Set one file explicitly to Unassigned, then separately clear/reset another override to scanner detection. Confirm these outcomes differ after reload.
4. Open Download selection, use Edit beside a member, and verify it opens the exact Files row without selecting a download, creating or resuming a queue item, or changing the group selection.
5. Reopen Download selection after refresh and verify category groups, member counts and total sizes match the Files projection.
6. Check a write-permitted user succeeds and a non-permitted user sees no available edit action. Force an API error if the established Dev procedure permits it and confirm no success message appears.

### Nur umgestellt, muss aussehen wie vorher

1. Files-tab download, copy-link, checkbox selection and PDF manual shortcut, open, remove and reassign behavior on desktop and mobile.
2. Existing download selection checkboxes, group disclosure and queue behavior on desktop and mobile.

No main, release, Portainer restart or deployment approval is implied.
