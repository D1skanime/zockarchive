---
quick_id: 261218-lkf
job_id: 261218-2915
phase: 77
scope: frontend-typecheck-download-category-fixtures
---

# Quick-Plan: Frontend-Typecheck-Felder ergänzen

Die bestehenden Queue-Testfixtures erhalten das inzwischen verpflichtende
`download_category`-Feld von `DownloadOrderEntryResponse`. Produktcode und
Testerwartungen bleiben unverändert.

## Nachweis

- `npm run typecheck`
- `git diff --check`
- Keine Testsuite und keine neuen Tests vor der Live-UAT.
