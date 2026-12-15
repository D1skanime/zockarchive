---
quick_id: 261215-l2k
job_id: 261214-67de
status: complete
date: 2026-12-15
---

# Gate14-Auswertungsblockade analysiert

## Umsetzung

- Der veraltete Testimport von `_as_utc` nutzt nun das zuständige
  Download-Session-Lifecycle-Modul statt der absichtlich schmalen
  `download_transfers_handler`-Fassade. Produktcode blieb unverändert.
- Der gezielte Phase34-MariaDB-Lauf erzeugte nach der Korrektur regulär
  `evidence/backend.xml`; Mount, Copy-Pfad und Cleanup sind damit für den
  betroffenen Checkout-Pfad nachgewiesen.

## Externer Harness-Befund

- Gate14s Vitest-Rohreport enthält 1.845 Assertion-Ergebnisse, davon 1.811
  bestanden und 34 fehlgeschlagen. Fünf gemeldete Dateien enthalten bewusst
  keine Assertions. `ki/regression_reports.py::vitest_cases` bricht derzeit
  bei der ersten leeren Suite ab, bevor es die vollständige Assertion-Zahl
  gegen `numTotalTests` prüft. Deshalb wurden keine Fälle in `tests.json`
  gespeichert. Kleinster externer Fix: leere Suites überspringen und die
  bestehende Gesamtzahl-Prüfung beibehalten. So bleiben die 34 tatsächlichen
  Fehler sichtbar und leere Suite-Reports werden nicht als Pass behandelt.
- Das fehlende `backend.xml` von Gate14 war keine Mount- oder Cleanup-Ursache:
  die Vollcollection brach vor der Testausführung am alten Import ab und
  schrieb nur `collection.xml`. Der gezielte korrigierte Lauf legt
  `backend.xml` ab; seine temporären Container, Volumes und Netzwerke wurden
  vollständig entfernt.

## Verifikation

- Die externe Parserfunktion reproduziert mit dem unveränderten Gate14-Report
  `EvidenceError: Vitest-Suite ohne Einzelergebnisse`.
- Rohreport-Zählung: 1.845 Assertions gleich `numTotalTests` 1.845.
- `python3 backend/tools/phase34.py backend --timeout 900 tests/handler/database/test_download_transfers_handler.py -q` — 18 bestanden, 3 bekannte Warnungen; `backend.xml` vorhanden, Cleanup sauber.

Kein Produktcode, keine UAT-Daten, kein Dev-Stack, keine Browserumgebung und
keine vollständige Suite wurden verändert oder neu gestartet. Die 34 im
Rohreport belegten Frontend-Fehler bleiben für den reparierten ki-run-Parser
offen; Main-Push und Beta-Release sind deshalb noch nicht freigegeben.
