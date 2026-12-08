---
id: 261208-jxm
title: Soften no-Hero contrast and document mobile metrics
status: complete
date: 2026-12-08
---

# No-Hero-Kontrast ohne Boxkante und mobile Metriken geklärt

## Umsetzung

- Die No-Hero-Abdunklung wird nicht mehr auf der Header-Box selbst gerendert.
  Eine überstehende, weichgezeichnete Pseudofläche trägt den lokalen radialen
  Kontrast, sodass alle sichtbaren Ränder in das Hintergrundmotiv auslaufen.
- Der Hero-spezifische Kontrast und die bestätigte mobile Hero-Kopf-Korrektur
  bleiben unverändert.
- Abschluss, Bewertung und Schwierigkeit sind mobil bewusst nicht in „Weitere
  Aktionen“: Der vorhandene Status-Button öffnet das Status-Sheet und bindet
  dort bei vorhandenem `rom_user` die drei `GameMetricsSections` ein. Dieser
  bestehende Bedienpfad wurde anhand von `GameActions.vue` und
  `GameActionBtn.vue` nachvollzogen und dokumentiert.

## Gezielte Nachweise

- `npm run typecheck` in `frontend/` erfolgreich.
- `npm run build` in `frontend/` erfolgreich. Bereits bekannte Hinweise zu
  `:deep`, Chunk-Größen und `vue3-pdf-app`-`eval` bleiben unverändert.
- `git diff --check` erfolgreich.
- Keine neuen Tests und keine Testsuite vor der Live-Abnahme ausgeführt.

## UAT-Grenze

Die angemeldete Browser-Sitzung liegt ausschließlich bei Root/Mensch. Es wurde
keine Sitzung, kein Cookie und kein Browser-Harness eingerichtet. Die reale
UAT des weichen Verlaufs und des Status-Sheets bleibt offen und wird nicht als
bestanden behauptet.
