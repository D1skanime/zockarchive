---
quick_id: 261206-uld
job_id: 261206-b825
title: ScreenScraper-Handler unter das Zeilenlimit bringen
status: completed
created: 2026-12-06
---

# Quick-Plan: ScreenScraper-Handler unter das Zeilenlimit bringen

## Befund

Das Quality Gate misst physische Zeilen. `backend/handler/metadata/ss_handler.py`
hat nach der vorigen PS3-Auslagerung weiterhin 452 Zeilen bei einem Limit von 450;
der Befund ist daher korrekt.

## Umsetzung

1. Die ausschließlich intern verwendete Extraktion der ScreenScraper-ID aus einem
   Dateinamen nach `ss_scan_state.py` verschieben, wo auch `SS_TAG_REGEX` definiert
   ist.
2. `ss_handler.py` auf die Modul-Hilfsfunktion umstellen und die dortige statische
   Methode einschließlich des nicht mehr benötigten Regex-Imports entfernen.
3. Statisch prüfen: keine verbliebenen Aufrufe der entfernten Methode, physische
   Zeilenzahl maximal 450, gezielter Lint/Typecheck und Diff-Check. Keine neuen
   Tests und keine Testsuite vor der Live-Abnahme.

## Abgrenzung

Kein Provideraufruf, keine Dev-Daten, keine Browserprüfung und keine Änderung des
PS3-Fallback-Verhaltens.
