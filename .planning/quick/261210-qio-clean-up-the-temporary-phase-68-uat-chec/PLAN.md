---
quick_id: 261210-qio
title: Temporären Phase-68-UAT-Checkout-Rest bereinigen
status: complete
---

# Temporären Phase-68-UAT-Checkout-Rest bereinigen

## Anlass

Die Root-Live-UAT für die Hero-Korrektur ist positiv und Beta 28 ist
freigegeben. Der anschließende Accept-Versuch wurde jedoch durch eine
unversionierte `0161_metadata_learning.py` im Checkout gestoppt. Die Datei darf
nicht Teil des Hero-Releases werden.

## Vorgehen

1. Die unversionierte Checkout-Datei auf Herkunft und Inhalt prüfen sowie die
   außerhalb des Checkouts liegende, schreibgeschützte UAT-Bindung identifizieren.
2. Ausschließlich den leeren Checkout-Rest entfernen. Die tatsächliche
   Revisionsdefinition bleibt im auftragsbezogenen temporären Verzeichnis, damit
   der bereits auf Revision 0161 stehende Dev-Datenbestand nicht verändert werden
   muss.
3. Sauberen Git-Status und das Fehlen einer getrackten 0161-Datei nachweisen;
   die bestehende authentifizierte Dev-Oberfläche anschließend auf Desktop und
   Mobil erneut aufrufen. Keine Produkt-, Datenbank-, Volume- oder
   Migrationsänderung und keine Testsuite.
