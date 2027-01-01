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

## Fortsetzung: Commit vor Dateilöschung

Der öffentliche Cleanup-Einstieg führt eigene Transaktionen aus und lehnt übergebene Sessions vor Wirkung ab. Er committet den Intent als PROCESSING, prüft in einer neuen rein lesenden Slot-/ROM-/Intent-Sperrtransaktion die aktuellen Referenzen und entfernt die Datei bei gehaltener ROM-Sperre. Nach deren Rollback zum Freigeben der Lesesperren wird der Intent separat abgeschlossen. Ein Fehler vor dem ersten Commit lässt die Datei unangetastet; ein Fehler des Abschluss-Commits nach erfolgreichem unlink lässt den PROCESSING-Intent für erneuten idempotenten Cleanup bestehen. Datenbank und Dateisystem bilden keine atomare Transaktion.

`PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX="$TMPDIR/za94-pycache" .venv/bin/python "$TMPDIR/za94-cleanup-commit-probe.py"`: isoliertes PostgreSQL-Teilschema und echte temporäre Datei. Injizierter erster Commitfehler erhielt Datei und PENDING-Intent, Fehler beim Abschluss-Commit hinterließ PROCESSING und ein Wiederholungslauf schloss ab. Eine konkurrierend unter ROM-Lock hinzugefügte Referenz erhielt die Datei bei Commit; bei Rollback wurde sie gelöscht. Fremde Session wurde vor der Dateioperation abgewiesen. Prozess-Flock und Löschfunktion wurden für den isolierten Temp-Pfad ersetzt; vollständiges Schema, MariaDB/MySQL und echter Storage-Resolver wurden nicht geprüft.
