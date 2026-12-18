---
quick_id: 261218-mal
job_id: 261218-2915
phase: 77
scope: rom24-preparation-backfill-dialog-width
---

# ROM24 preparation backfill and dialog width

## Goal

Make persisted legacy component classifications visible before source evidence is
ready, enqueue the existing evidence preparation after a ROM detail response,
and give only the download-selection dialog a usable desktop width.

## Steps

1. Reapply the existing scanner-owned classification to persisted component
   manifests without opening source files, preserving manual categories, then
   reload the detail projection before it is serialized.
2. Start the existing source-evidence lifecycle as a response background task.
   It claims only members without current evidence, so ready evidence remains
   reusable and the download action never starts a full preparation.
3. Set a local bounded desktop width on `DownloadSelectionDialog`; retain
   `ZADialog`'s established mobile behavior and do not implement the pending
   queue redesign.
4. Run targeted static verification only. No tests are added or run before
   Root's live UAT.

## Documentation decision

The existing source-evidence lifecycle and selection projection already
document their scanner ownership. This quick change only invokes that existing
lifecycle for persisted legacy manifests from the detail response, so concise
domain comments at the new boundary are sufficient; no architecture document
describes this internal response scheduling today.
