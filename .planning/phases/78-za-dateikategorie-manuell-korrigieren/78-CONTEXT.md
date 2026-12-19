# Phase 78: ZA: Dateikategorie manuell korrigieren - Context

**Gathered:** 2026-12-19
**Status:** Ready for planning

## ki-run Binding

**Job ID:** `261219-ea3d`
**Phase directory:** `.planning/phases/78-za-dateikategorie-manuell-korrigieren`
**Binding record:** `.planning/ki-run/261219-ea3d.json`

This phase is the sole GSD discuss, plan, execute and verify record for this
job. The binding record maps the same job ID to this exact phase directory.

<domain>
## Phase Boundary

Authorized users can correct the existing persisted download-category override
for one file or the existing Files-tab selection. The Files tab is the only
editing surface; download selection only directs a user to the respective file.
The work reuses the existing category endpoint and scanner persistence. It does
not add a classifier, scanner, transfer engine, or source-file mutation.

</domain>

<decisions>
## Implementation Decisions

### Editing surfaces
- The Files tab is the central editing surface.
- A small pencil next to each category opens a dialog with filename, previous
  category, a new-category selection, Save and Cancel.
- Existing file checkboxes enable a batch category action. The dialog shows the
  selected count, scope and mixed prior categories before saving.
- The available choices include main game, updates/patches, DLC, expansions,
  soundtrack, manual, artbook/extras and explicitly Unassigned.
- Reset to scanner detection is a separate deliberate action, never an alias
  for Unassigned.

### Download route and safety
- Download selection has no second category editor. Its per-member link opens
  Files at the relevant item, even when another file group is active.
- The link neither toggles a manifest checkbox nor starts, resumes or duplicates
  a queue entry.
- Category changes reuse the existing write permission and display API errors
  without a false success message. Batch results distinguish successes from
  failures.

### Persistence and compatibility
- The existing manual category override remains the sole durable source of a
  correction and survives reload plus regular scans.
- Category changes do not alter source bytes, paths, hashes, scan evidence or
  download readiness.
- Existing PDF manual assign, view, remove and reassign behavior stays intact.

### the agent's Discretion
- The agent may select existing global ZA primitives, dialog composition and
  localized wording that match current Files-tab conventions.
- A narrow shared category picker/composable is acceptable only when it avoids
  duplicated category lists without widening the feature beyond this phase.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `FilesTab.vue`, `FileRow.vue`, `useFilesTabSelection.ts` and
  `useFilesTabNavigation.ts` already provide the current checkbox selection,
  manual-PDF action, navigation query state, refresh callback and snackbar.
- `romApi.setFileDownloadCategory` uses the existing protected
  `PUT /api/roms/{rom_id}/files/{file_id}/download-category` endpoint.
- `DownloadSelectionDialog.vue` already owns manifest-member selection and can
  add a non-mutating route link.
- `ZADialog`, `ZASelect`, `ZABtn`, `ZACheckbox`, `useCan` and `useSnackbar`
  are the established v2 interaction, permission and feedback primitives.

### Established Patterns
- v2 UI state that describes an addressable detail subview lives in route query
  parameters; Files navigation already syncs `tab`, `subtab` and `component`.
- API mutation callers show success only after completion, retain in-place
  loading state and use `useSnackbar` for failures.
- Backend persistence resolves a manifest member from a ROM-relative catalog
  path and stores `manual_category`, rather than reading or copying sources.

### Integration Points
- `backend/endpoints/roms/files.py` is the authorization and durable category
  boundary; no backend contract change is presumed unless batch ergonomics
  cannot be safely composed from the existing endpoint.
- The Files projection and DownloadSelectionDialog both consume the persisted
  category supplied by the detailed-ROM/download manifest contract.
- `docs/BACKEND_ARCHITECTURE.md` documents scanner category precedence and
  manual/PDF projections; frontend architecture documentation should describe
  the Files-tab editing entry point if a reusable UI piece is introduced.

</code_context>

<specifics>
## Specific Ideas

Root will use safe, small Dev BIN fixtures named analogously to
`fg-optional-bonus-soundtracks.bin`. Live UAT covers single soundtrack to main
game, a multi-select change to DLC/expansion, reload, regular scan, consistent
Files/download groups/counts/sizes, permissions/errors and retained handbook
behavior on desktop and mobile. The known production count mismatch (Files 13,
download 14 because of `QuickSFV.ini`) is diagnostic only and is not a general
Files-tab rewrite.

</specifics>

<deferred>
## Deferred Ideas

None. Storybook and automated behavior tests for this change are deferred
until explicit post-UAT approval under the project workflow.

</deferred>
