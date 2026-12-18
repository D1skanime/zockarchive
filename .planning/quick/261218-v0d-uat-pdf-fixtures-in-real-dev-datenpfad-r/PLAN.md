---
quick_id: 261218-v0d
status: complete
job_id: 261218-2915
---

# UAT: real Dev PDF fixtures

## Scope

Retain the Root-accepted manual reassignment and responsive dialog behavior.
Repair only the two malformed PDF fixture files in the Dev library path used by
the running environment. Do not alter application UI, scanner rules, or
database readiness records.

## Plan

1. Confirm the exact Dev source paths contain literal backslash-n bytes rather
   than line endings, and replace both affected files with valid multi-page PDF
   documents at those exact paths.
2. Validate each replacement with a PDF parser, byte/newline checks, and
   inspect the regular file metadata needed by the scanner cache/version flow;
   do not write artificial persistent readiness values.
3. Record the source-only fixture change, targeted checks, and Root-owned
   browser UAT handoff in the quick summary and state, then commit.

## Acceptance

- Reference.pdf and Artwork.pdf each parse as a two-page PDF at the real Dev
  library paths.
- Neither file contains literal backslash-n line separators.
- No product UI, downloader, scanner rule, database state, or test suite is
  changed.
