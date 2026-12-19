# Phase 78: Technical Research

## Existing contract

- `PUT /api/roms/{rom_id}/files/{file_id}/download-category` accepts every
  `DownloadCategory` or `null`. Its existing handler enforces `ROMS_WRITE`,
  confirms ROM/file ownership, then writes only the manifest member's manual
  category. No source read, copy, path mutation or rehash occurs.
- `RomComponentManifestMember.download_category` gives a persisted manual
  category precedence over scanner detection. The model stores explicit
  Unassigned as an override, while `null` is the reset-to-detection operation.
- `FilesTab` already has a refresh callback, a permission computed, selection
  state and route-query synchronized subtab/component filters. `FileRow` owns
  the compact trailing row actions.
- `DownloadSelectionDialog` is the only place that groups the prepared
  manifest for download; it currently has member checkboxes but no category
  editor.

## Recommended implementation

Build a focused Files-tab category editor composite and a small shared category
presentation module. It will use the current single-file endpoint for selected
files with `Promise.allSettled`, keep each successful mutation durable, refresh
the ROM projection once, and report a mixed result accurately. This preserves
the existing API, avoids scanner or DB work, and lets the UI distinguish reset
(`null`) from explicit `unassigned`.

Route a download member to Files with `tab=files` and a stable file identifier
or manifest-relative path. FilesTab consumes that query, switches to All Files
if necessary, exposes the matching row, then clears the transient focus flag.
The click remains separate from selection checkbox handlers.

## Risks and constraints

- The detailed ROM files and prepared manifest use distinct category unions:
  map only through the generated `DownloadCategory` vocabulary, never filename
  inference.
- A batch result may be partial because the persisted endpoint is per file.
  The dialog must not claim total success; it must preserve selection so a user
  can understand and retry failures.
- Existing manual PDF quick assignment must keep its direct shortcut and use
  the same existing API.
- No tests are added or run until post-UAT approval. Pre-UAT verification is
  limited to typecheck, lint/build and inspection by Root.
