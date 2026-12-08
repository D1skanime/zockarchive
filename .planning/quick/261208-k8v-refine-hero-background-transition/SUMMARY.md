---
id: 261208-k8v
title: Hero-/Hintergrundübergang verfeinern
status: complete
date: 2026-12-08
---

# Hero-/Hintergrundübergang verfeinern

## Umsetzung

- Der begrenzte A/B-Hintergrund beginnt weiter innerhalb der kleinen Überlappung
  und wird über eine längere, transparente Maske sichtbar. Er bleibt damit unter
  dem Hero verankert und behält seinen vorhandenen zeitlichen Crossfade.
- Der Hero-spezifische Kontrastverlauf im unteren Detailbereich ist deutlich
  schwächer und länger auslaufend. Die Alpha-Maske des Hero-Bildes folgt
  derselben weichen Abstufung, statt in eine vollbreite dunkle Querbinde zu
  laufen.
- Die No-Hero-Darstellung und die gemeinsame Hintergrundverwaltung wurden nicht
  verändert. Die Architektur-Dokumentation beschreibt die abgestimmten Ebenen.

## Nachweise

- `npm run typecheck` erfolgreich.
- `npm run build` erfolgreich. Ein vorheriger Build endete einmalig erst in der
  PWA-Precache-Nachbereitung; die gezielte Wiederholung erzeugte die Bundles und
  den Precache erfolgreich.
- `git diff --check` erfolgreich. Keine Testsuite gestartet.

## UAT-Grenze

Die angemeldete Browser-Sitzung ist ausschließlich bei Root verfügbar. Die
visuelle Prüfung der tatsächlichen Motive, des animierten Hero und des mobilen
Viewports bleibt daher für die Root-/Menschen-UAT offen.
