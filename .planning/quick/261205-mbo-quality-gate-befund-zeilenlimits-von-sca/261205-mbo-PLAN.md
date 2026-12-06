---
quick_id: 261205-mbo
title: Quality-Gate-Zeilenlimits durch kohärente Handler-Extraktion einhalten
status: planned
created: 2026-12-05
---

# Scan-Medienmodule unter die physischen Zeilenlimits bringen

## Ursache und Abgrenzung

Die beiden betroffenen Laufzeitmodule enthalten jeweils eine abtrennbare,
eigenständige Verantwortung. `scan_media_publication.py` bündelt neben der
unveränderlichen Batch-Publikation auch die dauerhafte Katalogreferenz-
Abstimmung. `scan_metadata_discovery.py` enthält neben Discovery eine kleine
Regel zum Übernehmen persistierbarer Providerfelder. Die Korrektur verschiebt
nur diese klaren Verantwortungen in eigene Handler-Module. Datenfluss,
öffentliche Kompatibilitätsimporte, Scan-Write-Fence und Medien-Lifecycle
bleiben unverändert. Es werden weder Tests noch Testsuiten gestartet oder
geändert.

## Umsetzung

1. **Medienreferenz-Abstimmung aus der Batch-Publikation auslagern.** Erstelle
   unter `backend/handler/filesystem/` ein fokussiertes Modul für das Bewahren
   bestehender Scan-Medienreferenzen und das Zusammenführen eines gescannten
   ROMs in den Katalog. Verschiebe `preserve_scan_media_references`,
   `preserve_current_scan_media` und `merge_scan_rom` unverändert mitsamt ihrer
   Session-, Suppression-, Pending- und expliziten-Leerantwort-Semantik dorthin.
   Die neue Implementierung darf `ScanMediaBatch` nur lokal zur Laufzeit aus
   `scan_media_publication` beziehen, damit kein Modulimportzyklus entsteht.
   Re-exportiere die drei etablierten Symbole aus
   `scan_media_publication.py`, damit bestehende Produktions- und Testimporte
   denselben Vertrag behalten. Entferne danach nicht mehr benötigte Imports,
   insbesondere `SimpleNamespace`, aus dem Publikationsmodul. Das Modul muss
   danach höchstens 450 physische Zeilen haben.

2. **Die reine Providerfeld-Projektion von Discovery trennen.** Erstelle ein
   kleines, auf diese Projektion beschränktes Handler-Modul mit
   `_apply_metadata_handler_fields`. Übernimm exakt die Ausschlussliste für
   abgeleitete Medien-, Metadata- und Title-Screen-Felder, damit nur
   persistierbare Providerattribute geschrieben werden. Stelle
   `scan_metadata_application.py` und die Kompatibilitätsfassade
   `scan_handler.py` direkt auf den neuen Export um; entferne die lokale
   Definition aus `scan_metadata_discovery.py`. Prüfe alle bestehenden Importe
   dieses Symbols, damit der etablierte `handler.scan_handler`-Importvertrag
   erhalten bleibt. `scan_metadata_discovery.py` muss danach höchstens 450
   physische Zeilen haben.

3. **Statisch prüfen und Quick-Artefakte abschließen.** Führe ausschließlich
   `trunk fmt` und `trunk check` für die geänderten Python-Dateien, einen
   whitespace-Diff-Check sowie eine physische Zeilenzählung der zwei
   Gate-Dateien aus. Starte keine Testdatei und keine Testsuite. Lege die
   `SUMMARY.md` mit den Extraktionsgrenzen, den tatsächlichen Zeilenzahlen und
   den ausgeführten statischen Nachweisen an. Ergänze den erledigten
   Quick-Task-Eintrag in `.planning/STATE.md`. Eine Architektur-Dokumentation
   ist nicht anzupassen, weil weder Domänenverantwortung noch Datenfluss nach
   außen geändert werden, sondern ausschließlich interne Modulgrenzen innerhalb
   des bestehenden Scan-Handlers.

## Direkt betroffene Dateien

- `backend/handler/filesystem/scan_media_publication.py`
- `backend/handler/filesystem/scan_media_references.py` (neu)
- `backend/handler/scan_metadata_discovery.py`
- `backend/handler/scan_metadata_fields.py` (neu)
- `backend/handler/scan_metadata_application.py`
- `backend/handler/scan_handler.py`
- `.planning/quick/261205-mbo-quality-gate-befund-zeilenlimits-von-sca/261205-mbo-PLAN.md`
- `.planning/quick/261205-mbo-quality-gate-befund-zeilenlimits-von-sca/SUMMARY.md`
- `.planning/STATE.md`

## Abnahmekriterien

- `backend/handler/filesystem/scan_media_publication.py` hat höchstens 450
  physische Zeilen, während die drei bisherigen öffentlichen Imports weiterhin
  verfügbar sind und die extrahierte Merge-Logik denselben Batch- und
  Write-Fence-Vertrag verwendet.
- `backend/handler/scan_metadata_discovery.py` hat höchstens 450 physische
  Zeilen; die Projektion verwirft weiterhin alle abgeleiteten Medienfelder und
  ist für Anwendung und Kompatibilitätsfassade erreichbar.
- Die statischen Formatter- und Lint-Checks für die geänderten Python-Dateien
  sowie `git diff --check` sind erfolgreich. Es werden keine Tests angelegt,
  geändert oder ausgeführt.
- `SUMMARY.md` und `STATE.md` dokumentieren nur die tatsächlich ausgeführte
  statische Verifikation.
