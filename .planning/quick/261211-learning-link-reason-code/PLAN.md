---
id: 261211-learning-link-reason-code
type: quick
status: complete
---

# Lokalisierter Grund für gelernte Verbindungen

## Befund

Die Lernverbindung speicherte und lieferte eine deutsche Erklärung als
Freitext. Dadurch konnte die vorhandene Lokalisierung des Zuordnungsdialogs in
der Einstellungsansicht nicht greifen.

## Plan

1. Den materialisierten Lernlink mit dem stabilen Reason-Code
   `learned_from_correction` statt deutschem Freitext befüllen.
2. Den Review-Endpunkt als Reason-Code-Vertrag und die bestehende
   Einstellungsansicht über den vorhandenen i18n-Key verbinden.
3. Typecheck/Build und die vorhandenen statischen Prüfungen ausführen; keine
   neue Testsuite oder Browser-Automation vor der erneuten menschlichen UAT.
