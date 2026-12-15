---
quick_id: 261215-lau
job_id: 261214-67de
status: complete
date: 2026-12-15
---

# Veraltetes Einzelwiederholen sichtbar gemacht

## Umsetzung

- Die Downloadübersicht behandelt einen beim Einzelwiederholen abgelehnten
  Manifestabruf mit HTTP 409 oder 410 als veralteten Download. Statt den Fehler
  nur in der Konsole zu protokollieren, ersetzt die Karte den irreführenden
  Browserübergabe-Status durch eine sichtbare Warnung.
- Die Warnung bietet die konkrete Aktion „Download erneut vorbereiten“. Sie
  führt zum Download-Tab desselben Spiels; dort bleibt die bestehende reguläre
  Manifestvorbereitung maßgeblich. Der alte Startknopf wird für den veralteten
  Eintrag nicht weiter angeboten.
- Andere Retry-Fehler sind ebenfalls als fehlgeschlagen sichtbar und können
  erneut ausgelöst werden.

## Verifikation

- `npm run typecheck` — grün.
- `npm run build` — grün; nur bekannte CSS-`deep`- und Chunkgrößenwarnungen.
- `trunk check --no-fix frontend/src/v2/components/Downloads/DownloadOverview.vue` — grün.

Es wurden keine Testsuiten und keine Browser-Harness gestartet. Die
verbindliche Projektregel verbietet agentenseitige Browser-UAT; Root prüft den
sichtbaren 409/410-Ablauf nach dem Commit im normalen Dev-Browser.
