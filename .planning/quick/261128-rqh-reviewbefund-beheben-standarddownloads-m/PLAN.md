---
id: 261128-rqh
title: Einzeldateien im Standarddownload erhalten
status: complete
job_id: 261127-4490
files_modified:
  - frontend/src/v2/composables/useBrowserDownloadQueue/index.ts
  - docs/FRONTEND_ARCHITECTURE.md
---

# Quick Plan: Einzeldateien im Standarddownload erhalten

## Objective

Den Reviewbefund beheben: Der Standarddownload soll nur für mehrere ausgewählte
Manifest-Mitglieder den strukturerhaltenden ZIP-Anhang aufrufen. Genau ein
Mitglied bleibt die bisherige direkte, autorisierte Datei-Auslieferung.

## Tasks

1. Den Ziel-URL-Zweig der bestehenden Browser-Queue so begrenzen, dass eine
   Einzeldatei ihre `member.download`-URL erhält und nur Mehrdatei-Manifeste
   `standard_delivery.download` verwenden.
2. Die Frontend-Architekturdokumentation auf denselben Auslieferungsvertrag
   präzisieren und die geänderte TypeScript-Datei scoped linten/typechecken.

## Verification

- Statische Prüfung: Eine Mitgliedschaft adressiert `member.download`; zwei
  oder mehr Mitglieder verwenden den ZIP-Anhang.
- `npm run typecheck` und ein auf die geänderte Datei begrenzter Lint-Lauf.
- Keine neue Testdatei und keine Testsuite vor der angeforderten Live-Abnahme.
