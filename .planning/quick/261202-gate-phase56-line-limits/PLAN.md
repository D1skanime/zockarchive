---
quick_id: 261202-gate-phase56-line-limits
title: Phase-56-Zeilenlimits durch fachliche Extraktion einhalten
status: complete
created: 2026-12-02
---

# Phase-56-Zeilenlimits durch fachliche Extraktion einhalten

## Plan

1. Die vier vom Gate benannten Dateien an stabilen fachlichen Grenzen in
   fokussierte Module zerlegen, ohne Downloader-, Manifest- oder Harness-Vertrag
   zu verändern.
2. Öffentliche Importpfade und CLI-Verhalten erhalten, jede benannte Datei unter
   450 logischen Zeilen bringen.
3. Nur gezielte Compile-/Trunk-Prüfungen und Zeilenzählung ausführen, keine
   Testsuiten starten; Ergebnis im Quick-Summary festhalten.
