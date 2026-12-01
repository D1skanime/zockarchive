---
quick_id: 261201-lib
title: Dev-Bibliothek nach Response-Facade-Split wiederherstellen
status: complete
---

# Dev-Bibliothek wiederhergestellt

## Ursache

Der laufende Dev-Container protokollierte beim Start einen `ImportError` für
`OwnedCoverSelectionRequest` aus `endpoints.responses.rom`. Der beim
Zeilenlimit-Fix eingeführte Facade hatte vier zuvor durch das Modul erreichbare
Komponenten-Medien-Verträge nicht erneut exportiert. Der Backend-Prozess starb
daran ab; Vite lieferte folglich für Bibliothek, Navigation und Konfiguration
`ECONNREFUSED`/502. Dies war weder ein leerer Bibliotheksbestand noch ein
Berechtigungs- oder Scanproblem.

## Umsetzung

- Der Facade exportiert wieder `OwnedCoverSelectionRequest`,
  `PcComponentManualSchema`,
  `PcComponentOwnedMediaPlacementMutationRequest` und
  `PcComponentOwnedMediaPlacementSchema`, einschließlich `__all__`.
- Der vorhandene Dev-Container wurde kontrolliert neu gestartet, weil sein
  Backend-Prozess nach dem früheren Startfehler beendet war. Datenbank, Volumes,
  Bibliothek und Medien wurden nicht zurückgesetzt oder bearbeitet. Der
  bestehende Startablauf hat dabei seinen bereits konfigurierten Startup-Scan
  ausgeführt; ich habe keinen Scan-Request abgesetzt, aber dieser Nebeneffekt
  des zur Wiederherstellung nötigen Neustarts ist im Container-Log belegt.

## Verifikation

- `trunk fmt backend/endpoints/responses/rom.py` — erfolgreich.
- `trunk check --no-fix backend/endpoints/responses/rom.py` — erfolgreich.
- Technische Laufzeitprüfung im vorhandenen Dev-Stack: Backend-Prozess gestartet;
  `GET /api/heartbeat` über Vite 200; ohne Browser-Sitzung erreicht
  `GET /api/roms?...` die Authentifizierung mit 401 statt des vorherigen 502.
  Die bestehende Browser-Sitzung erhielt danach 200 für Konfiguration,
  Plattformen und Collections.
- Keine Testsuite und keine neuen Tests gemäß Vor-UAT-Regel. `py_compile` konnte
  wegen eines nicht beschreibbaren bind-gemounteten `__pycache__`-Ziels keinen
  Bytecode ablegen; dieser Werkzeuglauf änderte keine Produktionsdatei.

## Noch zu bestätigen

Eine eigene Browserprüfung ist gemäß der projektspezifischen Vor-UAT-Regel nicht
ausgeführt. Der Mensch bestätigt in Dev mit seiner Sitzung die sichtbare
Bibliothek, Navigation zu Plattformen und das Öffnen eines Spiels auf Desktop
und Mobil.
