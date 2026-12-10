---
quick_id: 261210-vfr
title: Gespeicherten Frontend-Regressionsnachweis sicher diagnostizieren
status: complete
---

# Gespeicherten Frontend-Regressionsnachweis sicher diagnostizieren

## Anlass

Der gespeicherte Frontend-Vitest-Nachweis meldet 1916 bestandene Tests, wurde
aber vom externen Runner wegen eines nicht akzeptierten Prozessstatus verworfen.
Der Auftrag verlangt eine belegte Ursache ohne Abschwächung von Tests oder
beliebige Umdeutung eines grünen JSON-Berichts.

## Vorgehen

1. Den vorhandenen JSON-Nachweis mit derselben Parserlogik wie der Runner
   erneut lesen und dessen vollständige Pass-Zählung bestätigen.
2. Einen gezielten Frontend-Reporter-Lauf für die direkt betroffenen Hero-Tests
   ausführen, um Reporter und lokale Wrapper-Rückgabe einzugrenzen. Keine
   vollständige Regression wiederholen.
3. Den fehlenden Prozessstatus als externe Runner-Provenanzlücke dokumentieren
   und die kleinste sichere Korrektur benennen. Ohne aufgezeichneten Exitcode
   oder Signal ist keine kontrollierte Wiederverwendung des historischen
   Vollnachweises zulässig.
