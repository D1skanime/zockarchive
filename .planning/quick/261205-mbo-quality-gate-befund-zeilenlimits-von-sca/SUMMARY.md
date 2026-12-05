---
quick_id: 261205-mbo
title: Quality-Gate-Zeilenlimits durch kohärente Handler-Extraktion einhalten
status: complete
completed: 2026-12-05
---

# Scan-Medienmodule unter die Zeilenlimits zerlegt

Die Katalogreferenz-Abstimmung ist aus der unveränderlichen Batch-Publikation
in ein eigenes Handler-Modul umgezogen. Die kleine Projektion persistierbarer
Providerfelder liegt nun neben Discovery. Beide bisherigen öffentlichen
Importpfade bleiben erhalten.

## Umsetzung

- `scan_media_references.py` übernimmt das Bewahren bestehender Pfade, die
  gesperrte Snapshot-Abstimmung und den batchgebundenen Merge. Der bisherige
  Publikationsimport re-exportiert alle drei Symbole.
- `scan_metadata_fields.py` filtert abgeleitete Medien- und Metadata-Felder;
  Anwendung und Kompatibilitätsfassade importieren diese Projektion direkt.
- Die Gate-Dateien haben anschließend 440 beziehungsweise 435 physische
  Zeilen und liegen damit jeweils unter dem Limit von 450 Zeilen.

## Verifikation

- `trunk fmt` für die sechs geänderten Python-Dateien erfolgreich.
- `trunk check` für dieselben sechs Dateien erfolgreich, ohne Befunde.
- `git diff --check` erfolgreich.
- `wc -l backend/handler/filesystem/scan_media_publication.py backend/handler/scan_metadata_discovery.py` ergibt 440 und 435 Zeilen.
- Gemäß UAT-Regel wurden keine Tests angelegt, geändert oder ausgeführt.

## Abweichungen

- Der erste statische Check entfernte die Re-Exports als vermeintlich unbenutzte
  Importe. Sie wurden als explizite Alias-Re-Exports wiederhergestellt, damit
  der etablierte Importvertrag erhalten bleibt.
