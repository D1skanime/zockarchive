---
id: 261211-full-regression-rom-refactor
type: quick
status: complete
---

# Vollregression nach ROM-Aufteilung reparieren

## Befund

Die vollständige Regression findet private Abhängigkeiten und strukturelle
Verträge, die beim Aufteilen der ROM-Fassade nicht mit den verantwortlichen
Modulen verschoben wurden. Zwei neue Lern-Tests sind zusätzlich als nach dem
Startmanifest hinzugekommene Knoten offen, nicht als fehlgeschlagene Verträge.

## Plan

1. Die Runtime-NameErrors und verloren gegangenen Kompatibilitätsexporte in
   den zuständigen ROM-Modulen systematisch reparieren.
2. Quellstruktur- und Inventarverträge auf die fokussierten Module aktualisieren,
   ohne Schutz-, Speicher- oder Berechtigungsgrenzen abzuschwächen.
3. Die durch die Aufteilung betroffenen offenen Tests gezielt ausführen,
   zeitbedingte Befunde nur gemäß Auftrag behandeln, dann dokumentieren und
   committen.
