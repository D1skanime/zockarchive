---
quick_id: 261218-sf1
status: complete
job_id: 261218-2915
---

# UAT rest points: Files projection, PDF fixture, and mobile footer

## Result

- FilesTab now treats a persisted manifest `unassigned` override as the
  effective category. It is grouped under `Nicht zugeordnet`, shown with that
  category label, and its existing PDF-to-manual action becomes available again.
  A legacy `Manual/` folder or file category can no longer override that
  explicit removal decision.
- The existing ignored Dev-library Reference and Artwork UAT PDFs are valid
  two-page PDF documents. No database readiness or classification record was
  written; the normal Dev scanner remains responsible for reflecting source
  changes.
- The dialog footer is a focused component: desktop preserves its three-part
  action layout, while the xs layout stacks readable selection information and
  full-width actions.
- Documentation now records the explicit override precedence and focused
  responsive footer contract.

## Verification

- `trunk fmt` on all changed frontend files and documentation: passed.
- `git diff --check`: passed.
- `file` confirms Reference.pdf and Artwork.pdf as PDF 1.4 documents with
  two pages.
- `npm run typecheck`: passed.
- `npm run build`: passed (existing dependency/chunk-size warnings only).

No new tests or test suites were run before Live-UAT. Root retains the
authenticated browser verification; no accepted Live-UAT result is claimed.
