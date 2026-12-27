---
id: 261227-bra
title: Regression, Katalog-Locale-Sortierung und Identitätsdigests korrigieren
status: complete
wave: 1
depends_on: []
---

# Regression, Katalog-Locale-Sortierung und Identitätsdigests korrigieren

## Ausgangslage

Der zentrale Volltest meldet 19 neue Frontend-Fehler. Die offizielle
Katalogfunktion hat drei lokalisierte `settings`-Schlüssel ergänzt. Die Werte
sind vollständig vorhanden, stehen aber nicht in der vom Repository verlangten
alphabetischen Reihenfolge. Dadurch schlägt die bestehende ungeschwächte
Locale-Validierung fehl. Die unveränderliche Digest-Referenz des vorhandenen
Identitätstests enthält folglich noch die Vor-Katalog-Inhalte.

## Umsetzung

1. Die 18 geänderten `settings.json`-Dateien mit dem vorhandenen
   `check_i18n_sorted.py --fix` kanonisch sortieren, ohne Übersetzungen oder
   Schlüssel zu verändern.
2. Die expliziten Settings-Digests im bestehenden Identitätstest auf die
   kanonischen, geprüften Inhalte aktualisieren. Der Test bleibt ein exakter
   Digest-Vertrag für jede Sprache.
3. Ausschließlich die zwei vom Gate genannten Frontend-Testdateien und die
   zugehörigen Locale-Validatoren ausführen. Keine vollständige Suite starten.

## Abnahme

- Beide benannten Vitest-Dateien bestehen.
- Locale-Parität und alphabetische Sortierung bestehen.
- Der Diff enthält nur die kanonische Sortierung, feste erwartete Digests und
  die Quick-Artefakte.
