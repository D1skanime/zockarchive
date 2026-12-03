---
quick_id: 261202-gate-phase56-line-limits
title: Phase-56-Zeilenlimits durch fachliche Extraktion einhalten
status: complete
completed: 2026-12-03
---

# Phase-56-Zeilenlimits eingehalten

Die vier Gate-Dateien wurden an fachlichen Grenzen zerlegt, ohne parallele
Downloader oder veränderte öffentliche Verträge:

- `download_manifests_handler.py`: 579 auf 439 Zeilen. Evidenzpersistenz und
  Transferzugriff liegen nun in eigenen Datenbankmodulen.
- `download_manifest_transfer.py`: 611 auf 155 Zeilen. Capture/Identität und
  blockverifizierte Archiv-Ausgabe liegen in getrennten Transfermodulen.
- `roms_handler.py`: 505 auf 372 Zeilen. Download-spezifische Hilfen wurden
  ausgelagert.
- `measure_deterministic_zip64_delivery.py`: 1.141 auf 229 Zeilen. Fixture,
  Laufzeit- und Protokollhelfer wurden als kohärente Harness-Module getrennt.

Die bisherigen Importoberflächen beziehungsweise CLI-Einstiegspunkte bleiben
erhalten. Gezielte Trunk- und Compile-Prüfungen wurden ausgeführt. Es wurden
keine neuen Tests, keine Testsuiten und keine Browserläufe gestartet.
