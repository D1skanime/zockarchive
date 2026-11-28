---
id: 261128-rqh
status: complete
job_id: 261127-4490
---

# Summary: Einzeldateien im Standarddownload erhalten

## Cause

Der Standardpfad navigierte unabhängig von der Anzahl ausgewählter Manifest-
Mitglieder zu `standard_delivery.download`. Der serverseitige Anhang ist immer
ein ZIP und änderte damit Einzeldateien wie EXE, ISO und PKG ungewollt in ein
Archiv.

## Implementation

- `useBrowserDownloadQueue.start` verwendet bei genau einem Mitglied wieder
  dessen autorisierte `member.download`-URL.
- Nur zwei oder mehr Mitglieder verwenden den bestehenden ZIP-Anhang, damit
  relative Zielpfade von Ordnerspielen erhalten bleiben.
- Ein leeres Manifest startet keine Browsernavigation.
- Die Frontend-Architekturdokumentation beschreibt beide Auslieferungswege.

## Verification

- `npm run typecheck` bestanden.
- `trunk check src/v2/composables/useBrowserDownloadQueue/index.ts` bestanden;
  keine neuen Befunde (zwei bekannte bestehende Befunde).
- Keine neue Testdatei und keine Testsuite ausgeführt.
- Die angeforderte lokale Browser-Sichtprüfung wurde versucht: Firefox konnte
  wegen eines fehlenden installierten Playwright-Binaries nicht starten;
  Chromium erreichte auf der laufenden lokalen ZA-Instanz innerhalb des
  begrenzten Laufs keinen bestätigten Login-Zustand. Kein Download wurde gegen
  die unbekannte laufende Bibliothek ausgelöst und die Sichtprüfung wird daher
  nicht als Nachweis behauptet.
