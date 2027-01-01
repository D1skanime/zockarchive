---
phase: quick
plan: 270101-1ov
subsystem: media-recovery
---

# Cleanup-Recovery sperrt ROM vor abhängiger Zeile

Recovery hält zunächst wie bisher den Scan-Slot, ermittelt den möglichen Eigentümer, sperrt den ROM und liest erst danach den Cleanup-Intent aktuell unter Sperre. Ein zwischenzeitlicher Eigentümerwechsel führt vor Dateizugriff zum Konflikt; eine vorhandene fremde Session wird weder beendet noch zurückgesetzt, ausstehende Änderungen werden nicht automatisch geflusht.

## Nachweis

`PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX="$TMPDIR/za94-pycache" .venv/bin/python "$TMPDIR/za94-cleanup-recovery-probe.py"`: befülltes isoliertes PostgreSQL 16; tatsächliche dekorierte Recovery und `CatalogLifecycleHandler.remove_from_catalog` in zwei Sessions. Sowohl Recovery vor ROM-Löschung als auch Löschung vor Recovery warteten und liefen nach Commit und Rollback des Halters weiter. Der konkurrierende Eigentümerwechsel wurde abgewiesen. Die Intent-zu-ROM-Cascade war im synthetischen Schema als echter Fremdschlüssel vorhanden. Dateilöschung, Medienreferenzabfrage sowie Lifecycle-Retained-/Cleanup-Helfer waren ersetzt; kein vollständiges Produktionsschema, MariaDB, MySQL oder NAS geprüft.

`trunk check --ci backend/handler/filesystem/scan_media_recovery.py` und `git diff --check` bestanden. Keine neuen Dauertests oder echte Bestandsdaten.
