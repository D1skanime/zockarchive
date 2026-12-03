---
quick_id: 261203-dev-start-migration-import
title: Dev-Start mit einem Alembic-Kopf und entkoppeltem Evidenzvertrag reparieren
status: complete
created: 2026-12-03
---

# Dev-Start reparieren

## Plan

1. Die konkurrierenden Alembic-Köpfe ohne Umschreiben historischer Migrationen
   mit einer reinen Merge-Revision zusammenführen.
2. Den Evidenzvertrag aus dem initialisierenden Filesystem-Paket in ein neutrales
   Handler-Modul verschieben und Datenbankimporte darauf richten.
3. Den Migrationsgraphen, betroffene Imports und statische Checks prüfen; keine
   Daten zurücksetzen und keine Testsuite starten.
