---
id: 261208-jxm
title: Soften no-Hero contrast and document mobile metrics
status: in_progress
---

# No-Hero-Kontrast ohne Boxkante und mobile Metriken nachweisen

## Befund

Der radiale No-Hero-Verlauf liegt auf dem Header selbst und wird deshalb an
dessen Elementkante hart abgeschnitten. Das erzeugt weiter eine sichtbare
schwarze Karte. Die mobile Hero-Kopf-Reparatur ist dagegen bestätigt und bleibt
unverändert. Abschluss, Bewertung und Schwierigkeit gehören nicht in „Weitere
Aktionen“, sondern in das vorhandene Status-Sheet; der Code bindet dort bereits
`GameMetricsSections` ein, wenn ein Nutzerstatus vorhanden ist.

## Umsetzung

1. Die No-Hero-Kontrastfläche als überstehende, weichgezeichnete Pseudofläche
   hinter dem Header ausführen, damit sie an allen sichtbaren Rändern weich
   ausläuft, ohne Hintergrund und Lesbarkeit zu verlieren.
2. Hero-spezifische Kontrastbehandlung unverändert lassen.
3. Den vorhandenen mobilen Status-Sheet-Pfad für die drei Metriken in der
   Architekturdokumentation und dem Abschlussnachweis konkret festhalten.

## Nachweisgrenzen

Keine Tests oder Testsuiten vor der Live-Abnahme. Es laufen nur Typecheck,
Build und Diff-Prüfung. Die angemeldete Browser-UAT bleibt bei Root/Mensch;
keine Sitzung, Cookies oder neue Browser-Infrastruktur werden eingerichtet.
