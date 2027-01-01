---
phase: quick
plan: 270101-1eq
subsystem: download-evidence
---

# Quellenevidenz folgt dem ROM-Sperrvertrag

Claim sperrt den ROM vor Manifest-Mitgliedern und Source-Versionen. Publish und Fehlerbehandlung ermitteln den möglichen Eigentümer, sperren den ROM und prüfen die Beziehung danach mit einem aktuellen Sperr-Read erneut. Änderungen des Eigentümers und bereits ausstehende ORM-Änderungen werden abgewiesen. Die Capture-Phase bleibt zwischen eigenen kurzen Transaktionen; fremde Sessions werden weder abgeschlossen noch zurückgesetzt.

## Nachweis

`PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX="$TMPDIR/za94-pycache" .venv/bin/python "$TMPDIR/za94-source-evidence-probe.py"`: befülltes isoliertes PostgreSQL 16, echte Claim-/Publish-/Fehlerfunktionen und zwei Sessions. Jeder Schreibpfad wartete auf die ROM-Sperre und lief nach Commit bzw. Rollback des Halters; Writer-Rollback bewahrte die Version. Claim-Insert und Fehlerstatus wurden separat committet; ein konkurrierender Eigentümerwechsel führte zum Konflikt. Synthetisches Teilschema und ersetzter lokaler Prozess-Flock; keine echte Dateierfassung. Die Join-Abfrage wurde zusätzlich mit Produktions-ORM und PostgreSQL-Dialekt kompiliert. `trunk check --ci backend/handler/database/download_source_evidence_preparation.py`: bestanden.

MariaDB/MySQL, vollständiges Produktionsschema, frühere Fremdsession-Sperren und externe Dateiwirkungen wurden in dieser Quick-Probe nicht nachgewiesen. Keine neuen Dauertests, echte Bestandsdaten oder NAS-Zugriffe.
