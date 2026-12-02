---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: "05"
subsystem: deterministic ZIP64 delivery evidence
tags: [zip64, ranges, migrations, disposable-compose]
requires: [56-04]
provides: [isolated-zip64-evidence, archive-stream-correctness]
affects: [backend-downloads, frontend-download-contract]
tech-stack: [FastAPI, Alembic, MariaDB, PostgreSQL, Redis]
key-files:
  created: [.planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md]
  modified: [backend/utils/deterministic_zip64.py, backend/tools/measure_deterministic_zip64_delivery.py, docs/BACKEND_ARCHITECTURE.md, docs/FRONTEND_ARCHITECTURE.md]
decisions:
  - "The two Alembic heads are recorded with upgrade heads; only ZIP layout revision 0150 is downgraded in its fresh disposable database."
  - "Receipts are restricted to fresh TMPDIR paths and contain only redacted measurement facts."
metrics:
  large_member_bytes: 4296015872
  attachment_bytes: 4296040639
  completed: 2026-12-02
---

# Phase 56 Plan 05: Isolierte ZIP64-Evidenz Summary

Ein manuell gestarteter, vollständig bereinigter ZIP64-Harness belegt eine extrahierbare >4-GiB-Standard-Anlage mit korrekter Range-Matrix und beiden Wegwerf-SQL-Dialekten.

## Completed Tasks

1. Isolierten synthetischen PS3-Harness mit frischem TMPDIR-Root, redigiertem Receipt, Wegwerf-Compose, normaler Authentifizierung und Client-Extraktionsvergleich erstellt.
2. Reale Messwerte, Architekturvertrag und Browser-UAT-Grenzen dokumentiert; gezielte statische Prüfung, Frontend-Typecheck und Produktionsbuild ausgeführt.

## Key Results

- 4,296,015,872-Byte-Nichtnull-Member und extrahiertes Gegenstück haben identische SHA-256-Werte.
- 200/206/412/416 sowie If-Range-Verhalten wurden gegen die isolierte API gemessen.
- MariaDB und PostgreSQL bestanden den frischen 0150-Upgrade/Downgrade-Paarlauf sowie das anschließende `upgrade heads`.
- Die ZIP64-Zentralverzeichnis-Segmente werden jetzt erst nach allen lokalen Datenrecords gestreamt; zuvor war das fertige Archiv nicht extrahierbar.
- Browser-UAT wurde nicht ausgeführt und wird nirgends als bestanden behauptet.

## Deviations from Plan

### Auto-fixed Issues

1. [Rule 1 - Bug] Der Archive-Intervall-Streamer gab Central-Directory-Records zwischen lokalen Datenrecords aus, obwohl ihre berechneten Offsets am Ende des Archivs liegen.
   - Fix: lokale Records und Daten werden vollständig vor Central Directory und ZIP64-Tail ausgegeben.
   - Commit: `c0de64749`

2. [Rule 3 - Blocking] Der Alembic-Graph hat zwei Köpfe; ein globales `downgrade -1` berührte den nicht zugehörigen 0144-Zweig.
   - Fix: frischer gezielter 0150-Upgrade/Downgrade-Paarlauf, danach separates `upgrade heads`.

## Verification

- `trunk check` für ZIP64-/Delivery-/Harness-/Architekturdateien: bestanden.
- `npm run typecheck`: bestanden.
- `npm run build`: bestanden; vorhandene CSS-`:deep`- und Drittanbieter-`eval`-Warnungen blieben unverändert.
- Manueller isolierter Receipt r18: bestanden; danach Receipt, Root, Compose-Container und -Volumes entfernt.

## Self-Check: PASSED

Evidence, Harness, ZIP64-Fix und Dokumentation existieren; die Task-Commits sind im Branch vorhanden.
