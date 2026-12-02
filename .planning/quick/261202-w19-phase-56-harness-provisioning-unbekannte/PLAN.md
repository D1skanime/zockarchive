---
quick_id: 261202-w19
title: Phase-56-Harness-Provisioning unbekannten Seed-Abbruch diagnostizieren
status: planned
created: 2026-12-02
---

# Phase-56-Harness-Provisioning unbekannten Seed-Abbruch diagnostizieren

## Befund

Der aktuelle isolierte Vollablauf passiert Migration und Cleanup, meldet den
Provisioning-Fehler aber erneut als `provisioning-unknown`. Ohne konkrete,
redigierte Seed-Stufe ist dies kein verwertbarer Transfernachweis.

## Plan

1. Für jeden kontrollierten Seeder-Schritt einen stabilen Marker ausgeben und
   die Fehlerklassifikation auf Ausnahmeklasse, Exitstatus und letzten Marker
   begrenzen. Keine Exception-Texte, Pfade, SQL-Parameter, Zugangsdaten oder
   Token in Receipt oder Log übernehmen.
2. Nur bis zum konkreten Provisioning-Befund reproduzieren und die zugehörige
   isolierte Harness-Initialisierung beheben. Keine Produktänderung.
3. Den korrigierten Harness statisch prüfen. Der vollständige >4-GiB-
   Transferlauf wird erst nach diesem Fix frisch ausgeführt.
