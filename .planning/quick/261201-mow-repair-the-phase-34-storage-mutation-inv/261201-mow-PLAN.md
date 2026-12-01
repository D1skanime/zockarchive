---
quick_id: 261201-mow
title: Phase-34-Speicher-Mutationsinventur nach Archivschnitt berichtigen
status: complete
created: 2026-12-01
---

# Phase-34-Speicher-Mutationsinventur nach Archivschnitt berichtigen

## Befund

Der genaue Storage-Inventartest meldet zwei fehlende Mutationssymbole. Die
Archive-Fassade hält öffentliche Imports und Patch-Seams, während die beiden
Datei erzeugenden Extraktionsfunktionen nach dem bestehenden Schnitt in
`utils.archive_members` implementiert sind. Die Inventur zeigt noch auf die
Fassade und kann deshalb die tatsächliche Schreibgrenze nicht mehr prüfen.

## Umsetzung

1. Die zwei Inventurzeilen auf das verantwortliche Leaf-Modul umstellen,
   ohne Operationen, Speicherklassen, Policy oder Evidenz zu ändern.
2. Die Backend-Architekturdokumentation um die Inventurgrenze ergänzen.
3. Den bestehenden exakten Storage-Inventartest im isolierten Phase-34-Runner
   sowie scoped Formatting/Lint ausführen.

## Akzeptanzkriterien

- Die Inventur verweist auf die tatsächlichen schreibenden Funktionen.
- Der öffentliche `utils.archives`-Importpfad bleibt unverändert.
- Der exakte Discovery-Test bleibt eine vollständige Gleichheitsprüfung.

## Ergebnis

Die Inventur verfolgt die beiden schreibenden Archiv-Extraktionsfunktionen
jetzt im fachlich verantwortlichen Leaf-Modul. Die öffentliche Fassade und ihre
Monkeypatch-Seams bleiben unverändert.
