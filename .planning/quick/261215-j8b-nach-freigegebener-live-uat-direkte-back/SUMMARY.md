---
quick_id: 261215-j8b
job_id: 261214-67de
status: complete
date: 2026-12-15
---

# Direkte Tests nach freigegebener Standarddownload-UAT

## Umsetzung

- Der Backend-Endpunkttest prüft für neue und wiederverwendete Standard-Orders
  öffentliche Planeintrags-UUIDs, die zugehörige native Mitgliederroute,
  Claim, Beobachtung, Abschluss und einen unbekannten Entry-Fehlerpfad.
- Ein reiner Frontend-Test prüft die UUID-Zuordnung für Einzel- und
  Mehrfachauswahl und verwirft interne numerische IDs statt über Namen oder
  Position zu raten.
- Die globale Testdatenbank-Bereinigung entfernt Order-, Plan- und
  Dateiversionszeilen in FK-sicherer Reihenfolge. Es wurden keine
  Produktdateien geändert.

## Verifikation

- `npm run test -- src/v2/composables/useBrowserDownloadQueue/orderEntryMapping.test.ts` — 3 bestanden.
- `npm run typecheck` — bestanden.
- `python3 backend/tools/phase34.py backend --timeout 900 tests/endpoints/test_download_transfers.py -q` — 14 bestanden, 6 bekannte Warnungen.
- `trunk check --no-fix` für die drei geänderten Testdateien — ohne Befunde.

Keine Browserautomation, externe Dienste, vollständige Testsuite, Produktcode-,
UAT-Daten-, Merge- oder Release-Änderung wurde ausgeführt.
