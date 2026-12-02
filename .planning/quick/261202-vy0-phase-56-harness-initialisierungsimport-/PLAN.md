---
quick_id: 261202-vy0
title: Phase-56-Harness-Initialisierungsimport fs_platform_handler reparieren
status: planned
created: 2026-12-02
---

# Phase-56-Harness-Initialisierungsimport fs_platform_handler reparieren

## Befund

Nach dem Provisioning-Fix erreicht der isolierte Harness den Modellgraphen,
aber der Ersatzimport `main.app` scheitert in der Anwendungs-Startkette mit
dem redigierten `importerror-fs_platform_handler`. Migrationen und Cleanup
bleiben erfolgreich. Der Seeder braucht Modellregistrierung, nicht Router,
Filesystem-Handler oder ASGI-Initialisierung.

## Plan

1. Die vollständige ORM-Registrierung ohne Import der ASGI-Anwendung
   reproduzierbar bestimmen.
2. Nur im Harness einen expliziten, vom Web-Stack unabhängigen
   Modellregistrierungsimport einsetzen und die unpassende `main.app`-Kopplung
   entfernen.
3. Den isolierten Initialisierungspfad statisch überprüfen. Der große
   >4-GiB-Transferlauf wird erst nach Abschluss dieses Fixes erneut gestartet.

## Grenzen

Keine Produktmodule, Migrationslogik, Downloadlogik, Test-Suites,
Browserautomatisierung, Produktionsdaten oder NAS-Pfade sind Teil dieses
Quick-Tasks.
