---
quick_id: 261201-mow
title: Phase-34-Speicher-Mutationsinventur nach Archivschnitt berichtigen
status: complete
completed: 2026-12-01
commit: bbbd8852a
---

# Phase-34-Speicher-Mutationsinventur nach Archivschnitt berichtigen

## Ursache

Der Archivschnitt verlegte die Datei erzeugenden Implementierungen aus der
Kompatibilitäts-Fassade `utils.archives` nach `utils.archive_members`. Zwei
Inventurzeilen behielten jedoch den Fassadenmodul- und bei einer Funktion den
alten privaten Symbolnamen. Die exakte AST-Discovery meldete dadurch fehlende
beziehungsweise nicht zuordenbare Mutationsgrenzen.

## Umsetzung

- Die beiden Archiv-Mutationszeilen verweisen nun auf
  `utils.archive_members.extract_member_to_dir` und
  `utils.archive_members.extract_largest_archive_member`.
- Operations (`CREATE`), Herkunfts- und Zielklassen, Policy-Enforcement und
  vorhandene Evidenz blieben unverändert.
- Die Backend-Architektur beschreibt die Trennung zwischen Fassaden-Importpfad
  und schreibender Leaf-Implementierung.

## Verifikation

- `python3 backend/tools/phase34.py backend --dialect mariadb tests/handler/filesystem/test_storage_inventory.py -q`, 12 passed in einem isolierten Runner.
- `trunk fmt` und `trunk check` auf `storage_inventory.py` und
  `BACKEND_ARCHITECTURE.md`, grün.

Der erste gezielte Lauf bestätigte die Symbolabweichung ohne weitere Fehler;
nach der Namenskorrektur war derselbe vollständige betroffene Test grün.
