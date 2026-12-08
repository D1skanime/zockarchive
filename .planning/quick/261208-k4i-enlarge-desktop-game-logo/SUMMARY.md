---
id: 261208-k4i
title: Enlarge desktop game logo
status: complete
date: 2026-12-08
---

# Desktop-Spiellogo vergrößert

## Umsetzung

- Das ausgewählte Detail-Spiellogo darf auf Desktop bis zu 2,7 statt 2
  `4xl`-Tokens hoch werden: 102,6px statt 76px, also etwa 35 Prozent größer.
- Die bestehende Breitenbegrenzung und `object-fit: contain` erhalten das
  Seitenverhältnis und begrenzen sehr breite oder hohe Logos innerhalb der
  vorhandenen Kopfspalte.
- Die mobile Regel setzt die bisherige 76px-Grenze explizit zurück. Hero-Höhe,
  Cover, Aktionen, Navigation und die jüngsten Hintergrundkorrekturen wurden
  nicht verändert.
- Die Frontend-Architekturdokumentation beschreibt die abweichenden Desktop-
  und Mobilgrenzen.

## Gezielte Nachweise

- `npm run typecheck` in `frontend/` erfolgreich.
- `npm run build` in `frontend/` erfolgreich. Bestehende Hinweise zu
  `:deep`, Chunk-Größen und `vue3-pdf-app`-`eval` bleiben unverändert.
- `git diff --check` erfolgreich.
- Keine neuen Tests und keine Testsuite vor der Live-Abnahme ausgeführt.

## UAT-Grenze

Die angemeldete Browser-Sitzung liegt ausschließlich bei Root/Mensch. Es wurde
keine Sitzung, kein Cookie und kein Browser-Harness eingerichtet. Die reale
Desktop-/Mobil-UAT bleibt offen und wird nicht als bestanden behauptet.
