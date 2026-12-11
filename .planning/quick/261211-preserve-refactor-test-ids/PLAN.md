---
id: 261211-preserve-refactor-test-ids
type: quick
status: complete
---

# Gespeicherte ROM-Refactor-Testkennungen erhalten

## Befund

Der vorherige Vertrags-Fix ersetzte zwei bestehende parametrisierte Test-IDs.
Die Regression kann deren gespeicherte Pass-Evidenz deshalb nicht mehr
zuordnen, obwohl die Fachmodule korrekt geprüft werden sollen.

## Plan

1. Beide ursprünglichen Parametrisierung-IDs explizit stabilisieren.
2. Den extrahierten Besitzer weiterhin direkt auf EXTRACT- beziehungsweise
   DOWNLOAD-, MappingReadContext- und Preflight-Verträge prüfen.
3. Ausschließlich diese beiden gespeicherten Knoten ausführen, dokumentieren
   und committen.
