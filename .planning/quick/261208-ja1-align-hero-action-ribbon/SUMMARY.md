---
id: 261208-ja1
title: Align Hero action ribbon
status: complete
date: 2026-12-08
---

# Hero-Aktionsleiste an der Hero-Kante ausgerichtet

## Umsetzung

- `GameHeader` nutzt im Desktop-Hero-Modus die gesamte vorhandene Hero-Höhe
  als Rahmen und richtet den bestehenden Titel-/Metadaten-/Aktionsstapel unten
  aus.
- Die vorhandene runde Aktionsleiste hat dort keinen unteren Außenabstand mehr;
  ihre Unterkante endet damit an der unteren Kante des 300px-Hero-Bereichs.
  Der Abstand nach oben zu Logo und Plattform bleibt bewusst klein.
- Die mobile Regel stellt Höhe, Ausrichtung und Aktionsabstand auf den
  bisherigen natürlichen Dokumentfluss zurück.
- `docs/FRONTEND_ARCHITECTURE.md` beschreibt die Desktop-Ausrichtung und den
  mobilen Sonderfall.

## Gezielte Nachweise

- `npm run typecheck` in `frontend/` erfolgreich.
- `npm run build` in `frontend/` erfolgreich. Bestehende Hinweise zu
  `:deep`, Chunk-Größen und `vue3-pdf-app`-`eval` bleiben unverändert.
- `git diff --check` erfolgreich.
- Keine neuen Tests und keine Testsuite vor der Live-Abnahme ausgeführt.

## UAT-Grenze

Die angemeldete Browser-Sitzung liegt ausschließlich bei Root/Mensch. Daher
wurde weder eine Sitzung eingerichtet noch eine Browser-UAT behauptet. Root
prüft die Desktop-Ausrichtung und den mobilen natürlichen Fluss im bestehenden
Browser.
