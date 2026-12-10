---
quick_id: 261210-qmt
title: Temporäre Alembic-UAT-Bindung checkoutsauber machen
status: complete
---

# Temporäre Alembic-UAT-Bindung checkoutsauber machen

## Anlass

Die positive Root-Live-UAT für den Hero-Fix bleibt gültig. Die bisherige
UAT-Hilfe band nur `0161_metadata_learning.py` in einen zugleich als
`/app/backend` eingebundenen Checkout. Bei einer Container-Vorbereitung konnte
Docker dadurch das fehlende Hostziel als unversionierte Datei erneut anlegen.

## Vorgehen

1. Alle auf diesem Branch vorhandenen Alembic-Versionsdefinitionen in einen
   auftragsbezogenen temporären Ordner kopieren und die bereits identische,
   externe 0161-Definition ergänzen.
2. Den gesamten Versionsordner schreibgeschützt in den Container einhängen,
   statt eine Datei innerhalb des Checkout-Bind-Mounts zu überlagern.
3. Den erzeugten Checkout-Rest entfernen und die Lösung nach Container-Neustart,
   ki-run-Cleanup-Prüfung sowie authentifiziertem Desktop- und Mobilaufruf
   kontrollieren. Keine Produktmigration, Datenbank-, Volume- oder
   Medienänderung und keine Testsuite.
