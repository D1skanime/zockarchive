---
id: 261208-jt0
title: Repair mobile Hero header and no-Hero contrast
status: complete
date: 2026-12-08
---

# Mobilen Hero-Kopf und No-Hero-Kontrast korrigiert

## Umsetzung

- Im mobilen Hero-Zustand begrenzt nur die bestehende Hero-Medienebene ihre
  Höhe auf 300px. Der gestapelte Cover-/Header-Inhalt ist nicht mehr vom
  Hero-Container abgeschnitten und bleibt mit Logo, Plattform, Vor-/Zurück-
  Navigation und Hauptaktionen erreichbar.
- Der vorhandene mobile Status-Button ist als bereits bestehender Zugang zu
  Abschluss, Bewertung und Schwierigkeit bestätigt: Sein Status-Sheet enthält
  die drei `GameMetricsSections`; keine parallele Bedieneinheit wurde gebaut.
- Der No-Hero-Header verwendet nun eine weiche radiale lokale Abdunklung statt
  des harten seitlichen Rechtecks. Die Hintergrundgrafik bleibt sichtbar.
- Die Frontend-Architekturdokumentation beschreibt beide Verträge.

## Gezielte Nachweise

- `npm run typecheck` in `frontend/` erfolgreich.
- `npm run build` in `frontend/` erfolgreich. Bestehende Hinweise zu
  `:deep`, Chunk-Größen und `vue3-pdf-app`-`eval` bleiben unverändert.
- `git diff --check` erfolgreich.
- Keine neuen Tests und keine Testsuite vor der Live-Abnahme ausgeführt.

## UAT-Grenze

Die angemeldete Browser-Sitzung liegt ausschließlich bei Root/Mensch. Es wurde
keine Sitzung, kein Cookie und kein Browser-Harness eingerichtet. Die reale
Desktop-/Mobil-UAT bleibt deshalb offen und wird nicht als bestanden behauptet.
