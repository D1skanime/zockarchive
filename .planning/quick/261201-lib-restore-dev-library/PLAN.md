---
quick_id: 261201-lib
title: Dev-Bibliothek nach Response-Facade-Split wiederherstellen
status: complete
---

# Dev-Bibliothek wiederherstellen

## Befund

Der Dev-Frontend-Proxy erreicht Port 5000 nicht. Die Container-Logs belegen, dass
`endpoints.responses.rom` beim App-Start `OwnedCoverSelectionRequest` nicht mehr
exportiert. Der Fehler entstand im letzten Facade-Split und verhindert den Start
aller API-Routen; er ist kein leerer Bibliotheks- oder Berechtigungszustand.

## Umsetzung

1. Die öffentliche Importoberfläche des bisherigen `rom`-Moduls im Facade wieder
   vollständig re-exportieren, ohne Daten oder Scan-Zustand anzufassen.
2. Den vorhandenen Dev-Stack kontrolliert mit dem korrigierten Code starten und
   die API-Proxy-Verbindung sowie die Bibliotheksroute technisch prüfen.
3. Den tatsächlichen Nachweis, verbleibende Browser-UAT und die GSD-Statusdaten
   dokumentieren und den separaten Fix committen.

## Akzeptanzkriterien

- Der Backend-Prozess bindet wieder Port 5000 und der Vite-Proxy liefert für
  Bibliotheks-APIs keinen 502/`ECONNREFUSED` mehr.
- Die bestehenden Daten, Berechtigungen, Scanoperationen und Medien werden nicht
  verändert.
- Der Kompatibilitäts-Facade stellt die bisher intern verwendeten Response-Imports
  weiter bereit.
