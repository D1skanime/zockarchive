---
quick_id: 261218-v0d
status: complete
job_id: 261218-2915
---

# UAT: real Dev PDF fixtures

## Cause and implementation

The real Dev source files
`Games/pc/ZA-UAT-Download-Gruppen/Extra/Reference.pdf` and
`Games/pc/ZA-UAT-Download-Gruppen/Artbook/Artwork.pdf` had zero real line
endings and 43 literal backslash-n sequences. They were replaced at those exact
paths with valid two-page PDF 1.4 documents (888 bytes each). The source files
are intentionally ignored Dev fixtures, so this commit records the repair
workflow rather than adding fixture bytes to version control.

No database readiness, category, version, or cache value was written directly.
The normal Dev scan/version flow owns persistence for the changed source
metadata and cache-busting key.

## Verification

- Canonical-path resolution confirms both replacements are under this checkout's
  `Games/pc/ZA-UAT-Download-Gruppen/` tree.
- Both files have 43 real lines and zero literal backslash-n sequences.
- `pypdf` strict parsing confirms exactly two unencrypted pages for both
  files.
- `file` identifies both as PDF 1.4 documents with two pages.

The central `ki-run uat` adapter is intentionally unavailable from within the
active KI job, so no deployment or browser result is claimed. Root owns the
authenticated Live-UAT and normal scanner observation. No tests or test suites
were started.
