---
quick_id: 261218-k09
job_id: 261218-2915
phase: 77
status: complete
---

# Summary: Live-UAT remediation for download preparation

## Implemented

- `PcComponents` now passes the stored `download_selection` to the existing
  dialog. The dialog therefore uses its localized eight-group projection
  instead of falling back to component paths such as `base`.
- Removing a catalog manual now clears only that file's persistent manual
  category through the existing category endpoint. The confirmation states
  that original source bytes remain unchanged, and the file can be assigned
  again.
- The existing Dev source library contains two synthetic fixtures created by
  the regular mapping-bound quick scan without metadata providers:
  - ROM `7073`, `/rom/7073?tab=pc-components`,
    `ZA-UAT-Download-Gruppen`, 3,389 B.
  - ROM `7074`, `/rom/7074?tab=pc-components`,
    `ZA-UAT-Queue-Zweitspiel`, 39 B.

`7073` has persisted members for all eight groups: main game (four files,
344 B), updates (41 B), DLC (51 B), expansion (two files, 91 B), soundtrack
(39 B), manual (two-page `Manual/Operator_Guide.pdf`, 931 B), artbook/extras
(two-page `Artbook/Artwork.pdf`, 917 B), and unassigned (two files, 975 B).
`Extra/Reference.pdf` is deliberately initially unassigned, two pages and
943 B, for assignment/removal/reassignment. All bytes are local synthetic
placeholders. `Games/pc/ZA-UAT-Download-Gruppen/README-UAT-FIXTURE.txt`
documents that provenance. Existing `Games/UAT-PS3` remains the PS3 structure
fixture.

For safe change cases, only modify copies inside this fixture, run the same
quick scan with an empty provider list, and restore the original fixture text
after UAT: replace `setup.exe`, add `OST/track-02.mp3` or `Extra/bonus.zip`,
or remove `OST/track-01.mp3`. Do not touch other game directories.

## Verification

- The fixture PDFs are valid two-page PDF 1.4 documents.
- Locale JSON parsing, `npm run typecheck`, `npm run build`, and `git diff
  --check` pass. Existing CSS/dependency build warnings remain unchanged.
- No tests were added or started. No provider request, production mutation,
  new container, database reset, or second stack was used.

## Root Live-UAT handoff

Root explicitly owns the authenticated desktop/mobile click-through in the
already open Dev session. It remains unperformed by this agent, so this summary
does not assert a passed Live-UAT result. The technical remediation and fixture
handoff are complete; Root feedback determines any follow-up quick task.
