---
id: 261208-k8v
title: Refine Hero to background transition
status: in_progress
---

# Räumlichen Hero-/Hintergrundübergang verfeinern

## Befund

Die bewusst kleine Überlappung zwischen Hero und begrenztem A/B-Hintergrund
wird zusätzlich durch die starke obere Abdunklung von `r-v2-det__lower`
überlagert. Dadurch kann ein vollbreiter dunkler Querstreifen entstehen,
obwohl Hero- und Hintergrundmasken bereits weich verlaufen.

## Umsetzung

1. Nur im Hero-Zustand die A/B-Hintergrundmaske über eine längere, weiterhin
   kleine Überlappung auslaufen lassen; A/B-Crossfade und Abgrenzung unterhalb
   des Hero bleiben erhalten.
2. Die zusätzliche untere Detailabdunklung im selben Übergang abschwächen und
   verlängern, damit kein dunkler Balken entsteht und die bestehende gedämpfte
   Hintergrundstimmung erhalten bleibt.
3. Die vorhandene Hero-Maske mit expliziten Zwischenstufen auf ihren bereits
   weichen unteren Alpha-Auslauf festlegen, ohne Hero-Höhe oder Medienlayout zu
   ändern.
4. Architektur-Dokumentation aktualisieren.

## Nachweisgrenzen

Keine Tests oder Testsuite vor Live-UAT. Nur Typecheck, Build und Diff-Prüfung.
Die angemeldete Browser-UAT bleibt bei Root/Mensch; keine Sitzung, Cookies oder
Browser-Harness werden eingerichtet.
