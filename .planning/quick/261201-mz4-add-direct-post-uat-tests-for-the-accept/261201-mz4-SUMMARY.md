---
quick_id: 261201-mz4
title: Direkten Post-UAT-Vertrag für Archiv-Speichergrenze ergänzen
status: complete
completed: 2026-12-01
commit: 651103472
---

# Direkten Post-UAT-Vertrag für Archiv-Speichergrenze ergänzen

## Umsetzung

- `test_storage_inventory.py` enthält jetzt einen direkten Vertrag für die
  beiden Archiv-Extraktionsmutationen.
- Der Vertrag verlangt eine externe Read-only-Quelle, ein ZA-eigenes Ziel,
  ausschließlich `CREATE` sowie die vorhandene `OwnedCreate`-Autorisierung.
- Es wurden ausschließlich eine Testdatei und GSD-Artefakte geändert.

## Verifikation

- `python3 backend/tools/phase34.py backend --dialect mariadb tests/handler/filesystem/test_storage_inventory.py -q`, 13 passed im isolierten Runner.
- `python3 backend/tools/phase34.py backend --dialect mariadb tests/utils/test_archives.py::TestExtractLargestArchiveMember::test_returns_none_and_cleans_up_on_extract_failure -q`, 1 passed im isolierten Runner.
- `trunk fmt` und `trunk check` auf der geänderten Testdatei, grün.

Die zweite gezielte Prüfung bestätigt den bestehenden Fehlervertrag: Eine
fehlgeschlagene Extraktion liefert keinen Erfolg und hinterlässt keine
Teil-Datei.
