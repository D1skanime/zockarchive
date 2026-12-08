---
id: 261208-ja1
title: Align Hero action ribbon
status: in_progress
---

# Hero-Aktionsleiste an der Hero-Kante ausrichten

## Ausgangslage

Die Desktop-Hero-Kopfzeile ist nach dem kompakten 300px-Layout wieder sichtbar,
doch die runden Hauptaktionen sollen mit ihrer Unterkante exakt an der unteren
Kante des Hero-Bildbereichs enden. Logo und Plattform bleiben als kompakter
Block unmittelbar darüber. Mobil behält seinen bisherigen natürlichen Fluss.

## Umsetzung

1. Den bestehenden `GameHeader` im Desktop-Hero-Modus auf die verfügbare
   Hero-Höhe begrenzen und seinen vorhandenen vertikalen Stack am unteren Rand
   ausrichten.
2. Den Außenabstand der vorhandenen `GameActions` so setzen, dass ihre runden
   Buttons weder überstehen noch abgeschnitten werden; mobile Regeln setzen den
   normalen Fluss und die bisherigen Abstände zurück.
3. Die Frontend-Architekturdokumentation um diese Verantwortlichkeit ergänzen.

## Nachweisgrenzen

Keine Tests und keine Testsuite vor der Live-Abnahme. Typecheck, Build und
Diff-Prüfung laufen gezielt. Die authentifizierte Browser-UAT bleibt bei
Root/Mensch; der Agent richtet keine Sitzung, Cookies oder Browser-Harness ein.
