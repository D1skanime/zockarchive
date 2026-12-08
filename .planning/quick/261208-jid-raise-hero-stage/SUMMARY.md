---
id: 261208-jid
title: Raise desktop Hero stage
status: complete
date: 2026-12-08
---

# Desktop-Hero näher an die Navigation gerückt

## Umsetzung

- Der Desktop-Detailbereich mit darstellbarem Hero beginnt 32px höher und
  erhält dieselbe Höhe zusätzlich zurück. Hero, Cover, Header, Tabs und die
  begrenzte Hintergrundfläche folgen deshalb gemeinsam nach oben.
- Die Verschiebung nutzt ausschließlich die bereits transparente obere
  12%-Maskenzone des Hero-Mediums. Sichtbares Motiv bleibt unterhalb der festen
  Navigation; Hero-Höhe, horizontale Anordnung und Aktionsausrichtung wurden
  nicht verändert.
- Mobil und Details ohne Hero behalten ihre bisherigen Abstände.
- Die Frontend-Architekturdokumentation beschreibt die maskenbewusste
  Ankerung.

## Gezielte Nachweise

- `npm run typecheck` in `frontend/` erfolgreich.
- `npm run build` in `frontend/` erfolgreich. Bereits bekannte Hinweise zu
  `:deep`, Chunk-Größen und `vue3-pdf-app`-`eval` bleiben unverändert.
- `git diff --check` erfolgreich.
- Keine neuen Tests und keine Testsuite vor der Live-Abnahme ausgeführt.

## UAT-Grenze

Die angemeldete Browser-Sitzung ist ausschließlich bei Root/Mensch verfügbar.
Es wurde keine Sitzung, kein Cookie und kein Browser-Harness eingerichtet;
die reale Desktop-/Mobil-Prüfung bleibt für Root/Mensch offen.
