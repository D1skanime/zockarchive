---
quick_id: 261224-rom-media-refresh-source-scope
job_id: 261223-d4e0
status: in_progress
---

# ROM-spezifische Medienaktualisierung an Herkunft und Ergebnis koppeln

## Ziel

Eine Medienaktualisierung für eine einzelne ROM soll nur das Mapping ihrer
tatsächlichen Bibliotheksquelle verwenden, vorhandene native ScreenScraper- und
SteamGridDB-Identitäten als Herkunft für den regulären Katalogabruf akzeptieren
und einen Abruffehler dauerhaft sichtbar als Warnung ausweisen.

## Schritte

1. ROM-spezifische Scanbefehle auf die per bestehendem `path_mapping` ermittelte
   Quellzuordnung reduzieren, ohne die Checkpoint-Prüfung zu lockern.
2. Den Medien-Hydrator so erweitern, dass vorhandene ScreenScraper-,
   SteamGridDB- oder LaunchBox-Identitäten den regulären Abruf erreichen,
   statt eine alte URL fälschlich als unbekannte Herkunft abzulehnen.
3. Abruffehler als konkrete Provider-Medienwarnung zählen und im bestehenden
   Dialog dauerhaft als Warnstatus darstellen.
4. Backend- und Frontend-Architekturdokumentation sowie SUMMARY aktualisieren.
   Nur Typecheck/Compile/gezielte statische Prüfungen ausführen.
